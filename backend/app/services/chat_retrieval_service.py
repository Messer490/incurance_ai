import re
from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.services.retrieval_service import RetrievalResult, RetrievalService


TOKEN_RE = re.compile(r"[a-zа-яё0-9-]+", re.IGNORECASE)

STOPWORDS = {
    "а",
    "без",
    "бы",
    "в",
    "во",
    "где",
    "да",
    "для",
    "до",
    "его",
    "ее",
    "если",
    "же",
    "за",
    "и",
    "или",
    "их",
    "как",
    "какая",
    "какие",
    "какой",
    "когда",
    "кто",
    "ли",
    "либо",
    "может",
    "можно",
    "на",
    "над",
    "не",
    "о",
    "об",
    "от",
    "по",
    "при",
    "с",
    "со",
    "такое",
    "то",
    "у",
    "что",
    "это",
}

REFUSAL_TERMS = {
    "отказ",
    "отказа",
    "отказать",
    "отказывает",
    "отказал",
    "отказано",
    "освобождение",
    "освобождения",
    "освободить",
    "освобождается",
    "освобожден",
}

PAYMENT_TERMS = {
    "выплата",
    "выплате",
    "выплату",
    "выплаты",
    "выплат",
    "страховая",
    "страховой",
    "страховую",
    "страховые",
}

INSURER_TERMS = {
    "страховщик",
    "страховщика",
    "страховщиком",
    "страховщику",
}

TERM_TERMS = {
    "срок",
    "сроки",
    "сроков",
    "сроком",
    "течение",
    "дней",
    "день",
}

DEFINITION_TERMS = {
    "что",
    "такое",
    "кто",
    "понятие",
    "определение",
}


@dataclass(frozen=True)
class ChatRetrievalResult:
    result: RetrievalResult
    chat_rank_score: float
    rank_position: int


class ChatRetrievalService:
    def __init__(self, retrieval_service: RetrievalService | None = None) -> None:
        self.retrieval_service = retrieval_service or RetrievalService()

    def search(
        self,
        db: Session,
        *,
        query: str,
        limit: int,
    ) -> list[ChatRetrievalResult]:
        candidate_limit = max(limit * 6, 30)

        candidate_results: dict[UUID, RetrievalResult] = {}

        for candidate_query in self._candidate_queries(query):
            results = self.retrieval_service.search(
                db,
                query=candidate_query,
                limit=candidate_limit,
            )

            for result in results:
                existing = candidate_results.get(result.chunk_id)

                if existing is None or result.final_score > existing.final_score:
                    candidate_results[result.chunk_id] = result

        reranked = self.rerank(query=query, results=list(candidate_results.values()))
        deduplicated = self._deduplicate_articles(reranked)

        return self._renumber(deduplicated)[:limit]

    def rerank(
        self,
        *,
        query: str,
        results: list[RetrievalResult],
    ) -> list[ChatRetrievalResult]:
        if not results:
            return []

        query_tokens = self._important_tokens(query)
        normalized_query = self._normalize(query)

        scored_results = [
            (result, self._rerank_score(result, query_tokens, normalized_query))
            for result in results
        ]

        sorted_results = sorted(
            scored_results,
            key=lambda result: (
                -result[1],
                -result[0].final_score,
                result[0].document_title,
                result[0].chunk_index,
            ),
        )

        return [
            ChatRetrievalResult(
                result=result,
                chat_rank_score=round(chat_rank_score, 4),
                rank_position=index,
            )
            for index, (result, chat_rank_score) in enumerate(sorted_results, start=1)
        ]

    def _candidate_queries(self, query: str) -> list[str]:
        normalized_query = query.strip()
        query_tokens = self._important_tokens(query)

        queries = [normalized_query]

        question_has_refusal = self._has_terms(query_tokens, REFUSAL_TERMS)
        question_has_payment = self._has_terms(query_tokens, PAYMENT_TERMS)
        question_has_insurer = self._has_terms(query_tokens, INSURER_TERMS)
        question_has_term = self._has_terms(query_tokens, TERM_TERMS)
        question_has_definition = self._has_terms(query_tokens, DEFINITION_TERMS)

        if question_has_refusal and question_has_payment:
            queries.extend(
                [
                    "Основания освобождения страховщика от осуществления страховой выплаты",
                    "отказ в страховой выплате",
                    "страховщик вправе отказать в страховой выплате",
                ]
            )

        if question_has_term and question_has_payment:
            queries.extend(
                [
                    "Порядок осуществления страховой выплаты",
                    "срок страховой выплаты",
                    "страховая выплата производится в течение дней",
                ]
            )

        if question_has_definition and question_has_insurer:
            queries.extend(
                [
                    "Страховщик",
                    "Страховщик лицо осуществляющее страхование",
                ]
            )

        return self._unique_queries(queries)

    def _rerank_score(
        self,
        result: RetrievalResult,
        query_tokens: set[str],
        normalized_query: str,
    ) -> float:
        article_title = self._normalize(result.article_title or "")
        chapter_title = self._normalize(result.chapter_title or "")
        document_title = self._normalize(result.document_title)
        preview = self._normalize(result.preview)

        article_title_tokens = set(self._tokenize(article_title))
        chapter_title_tokens = set(self._tokenize(chapter_title))
        document_title_tokens = set(self._tokenize(document_title))
        preview_tokens = set(self._tokenize(preview))

        score = result.final_score

        score += self._query_overlap_boost(query_tokens, article_title_tokens, weight=12, cap=60)
        score += self._query_overlap_boost(query_tokens, preview_tokens, weight=5, cap=35)
        score += self._query_overlap_boost(query_tokens, chapter_title_tokens, weight=3, cap=15)
        score += self._query_overlap_boost(query_tokens, document_title_tokens, weight=2, cap=10)

        if "keyword" in result.matched_by:
            score += 20

        if "vector" in result.matched_by:
            score += 3

        score += self._legal_intent_boost(
            query_tokens=query_tokens,
            normalized_query=normalized_query,
            article_title=article_title,
            preview=preview,
            article_number=result.article_number,
        )

        return score

    def _legal_intent_boost(
        self,
        *,
        query_tokens: set[str],
        normalized_query: str,
        article_title: str,
        preview: str,
        article_number: str | None,
    ) -> float:
        score = 0.0

        question_has_refusal = self._has_terms(query_tokens, REFUSAL_TERMS)
        question_has_payment = self._has_terms(query_tokens, PAYMENT_TERMS)
        question_has_insurer = self._has_terms(query_tokens, INSURER_TERMS)
        question_has_term = self._has_terms(query_tokens, TERM_TERMS)
        question_has_definition = self._has_terms(query_tokens, DEFINITION_TERMS)

        title_has_refusal = self._contains_any(article_title, ["отказ", "освобожд"])
        title_has_payment = self._contains_any(article_title, ["выплат"])
        title_has_insurer = self._contains_any(article_title, ["страховщик", "страховщика"])

        preview_has_refusal = self._contains_any(preview, ["отказ", "освобожд"])
        preview_has_payment = self._contains_any(preview, ["выплат"])
        preview_has_insurer = self._contains_any(preview, ["страховщик", "страховщика"])

        if question_has_refusal and question_has_payment:
            if title_has_refusal and title_has_payment:
                score += 100

            if title_has_refusal and title_has_payment and title_has_insurer:
                score += 45

            if preview_has_refusal and preview_has_payment:
                score += 50

            if preview_has_refusal and preview_has_payment and preview_has_insurer:
                score += 25

            if article_number in {"839", "29", "22"} and (
                (title_has_refusal and title_has_payment)
                or (preview_has_refusal and preview_has_payment)
            ):
                score += 25

            if (
                self._contains_any(article_title, ["порядок осуществления страховой выплаты"])
                and not title_has_refusal
            ):
                score -= 25

            if self._contains_any(article_title, ["форма договора", "сведения представляемые"]):
                score -= 30

        if question_has_term and question_has_payment:
            if self._contains_any(article_title, ["порядок осуществления страховой выплаты"]):
                score += 70

            if self._contains_any(preview, ["течение", "дней", "рабочих дней"]):
                score += 35

        if question_has_definition and question_has_insurer:
            if article_title == "страховщик":
                score += 90

            if self._contains_any(preview, ["страховщик лицо", "осуществляющее страхование"]):
                score += 50

        if normalized_query and article_title and article_title in normalized_query:
            score += 10

        return score

    def _deduplicate_articles(
        self,
        results: list[ChatRetrievalResult],
    ) -> list[ChatRetrievalResult]:
        seen: set[tuple[str, str]] = set()
        deduplicated: list[ChatRetrievalResult] = []

        for item in results:
            article_number = item.result.article_number

            if not article_number:
                deduplicated.append(item)
                continue

            key = (str(item.result.document_id), article_number)

            if key in seen:
                continue

            seen.add(key)
            deduplicated.append(item)

        return deduplicated

    def _renumber(
        self,
        results: list[ChatRetrievalResult],
    ) -> list[ChatRetrievalResult]:
        return [
            ChatRetrievalResult(
                result=item.result,
                chat_rank_score=item.chat_rank_score,
                rank_position=index,
            )
            for index, item in enumerate(results, start=1)
        ]

    def _query_overlap_boost(
        self,
        query_tokens: set[str],
        candidate_tokens: Iterable[str],
        *,
        weight: float,
        cap: float,
    ) -> float:
        candidate_stems = {
            self._stem(token)
            for token in candidate_tokens
            if token and token not in STOPWORDS
        }

        overlap_count = len(query_tokens & candidate_stems)
        return min(cap, overlap_count * weight)

    def _important_tokens(self, text: str) -> set[str]:
        return {
            self._stem(token)
            for token in self._tokenize(self._normalize(text))
            if token and token not in STOPWORDS
        }

    def _normalize(self, text: str) -> str:
        return " ".join(TOKEN_RE.findall(text.lower().replace("ё", "е")))

    def _tokenize(self, text: str) -> list[str]:
        return TOKEN_RE.findall(text)

    def _stem(self, token: str) -> str:
        return token[:6] if len(token) > 6 else token

    def _has_terms(self, query_tokens: set[str], terms: set[str]) -> bool:
        return bool(query_tokens & {self._stem(self._normalize(term)) for term in terms})

    def _contains_any(self, text: str, fragments: list[str]) -> bool:
        return any(self._normalize(fragment) in text for fragment in fragments)

    def _unique_queries(self, queries: list[str]) -> list[str]:
        seen: set[str] = set()
        unique: list[str] = []

        for query in queries:
            normalized = query.strip()

            if not normalized:
                continue

            key = self._normalize(normalized)

            if key in seen:
                continue

            seen.add(key)
            unique.append(normalized)

        return unique