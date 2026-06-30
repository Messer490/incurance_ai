from uuid import UUID, uuid4

from app.services.chat_retrieval_service import ChatRetrievalService
from app.services.retrieval_service import RetrievalResult, RetrievalService


def make_result(
    *,
    document_title: str,
    article_number: str,
    article_title: str,
    preview: str,
    document_id: UUID | None = None,
    chunk_id: UUID | None = None,
    final_score: float = 15.0,
    keyword_score: float = 0.0,
    vector_score: float = 40.0,
    matched_by: list[str] | None = None,
) -> RetrievalResult:
    base_article_number = article_number.split("-")[0]
    chunk_index = int(base_article_number) if base_article_number.isdigit() else 0

    return RetrievalResult(
        document_id=document_id or uuid4(),
        document_title=document_title,
        chunk_id=chunk_id or uuid4(),
        chunk_index=chunk_index,
        chapter_title="Глава тестовая",
        article_number=article_number,
        article_title=article_title,
        preview=preview,
        keyword_score=keyword_score,
        vector_score=vector_score,
        final_score=final_score,
        matched_by=matched_by or ["vector"],
    )


def test_chat_reranker_prioritizes_refusal_payment_sources() -> None:
    service = ChatRetrievalService()
    question = "Когда страховщик может отказать в выплате?"

    article_814 = make_result(
        document_title="ГКРК Глава 40",
        article_number="814",
        article_title="Страховщик",
        preview="Страховщик осуществляет страхование.",
        final_score=30.0,
    )
    article_839 = make_result(
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Решение об отказе в страховой выплате принимается страховщиком.",
        final_score=15.0,
    )
    article_1 = make_result(
        document_title="ОГПОВТС",
        article_number="1",
        article_title="Основные понятия",
        preview="Основные понятия, используемые в настоящем Законе.",
        final_score=28.0,
    )
    article_29 = make_result(
        document_title="ОГПОВТС",
        article_number="29",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Страховщик вправе отказать в страховой выплате.",
        final_score=14.0,
    )

    reranked = service.rerank(
        query=question,
        results=[article_814, article_839, article_1, article_29],
    )
    reranked_articles = [item.result for item in reranked]

    assert reranked_articles.index(article_839) < reranked_articles.index(article_814)
    assert reranked_articles.index(article_29) < reranked_articles.index(article_814)
    assert reranked_articles.index(article_839) < reranked_articles.index(article_1)
    assert reranked_articles.index(article_29) < reranked_articles.index(article_1)
    assert [item.rank_position for item in reranked] == [1, 2, 3, 4]
    assert all(item.chat_rank_score > item.result.final_score for item in reranked[:2])


def test_chat_reranker_keeps_exact_refusal_sources_above_generic_articles() -> None:
    service = ChatRetrievalService()
    question = "Когда страховщик может отказать в выплате?"

    generic_form_article = make_result(
        document_title="ГКРК Глава 40",
        article_number="825",
        article_title="Форма договора страхования",
        preview=(
            "Договор страхования заключается в письменной форме путем "
            "составления сторонами договора страхования."
        ),
        final_score=90.0,
        matched_by=["vector"],
    )
    generic_disclosure_article = make_result(
        document_title="ГКРК Глава 40",
        article_number="832",
        article_title="Сведения, представляемые страхователем при заключении договора",
        preview=(
            "При заключении договора страхователь обязан сообщить страховщику "
            "известные страхователю обстоятельства."
        ),
        final_score=85.0,
        matched_by=["vector"],
    )
    exact_refusal_article = make_result(
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview=(
            "Страховщик вправе полностью или частично отказать страхователю "
            "в страховой выплате."
        ),
        final_score=20.0,
        matched_by=["keyword", "vector"],
    )

    reranked = service.rerank(
        query=question,
        results=[generic_form_article, generic_disclosure_article, exact_refusal_article],
    )
    reranked_articles = [item.result for item in reranked]

    assert reranked_articles[0] == exact_refusal_article
    assert reranked_articles.index(exact_refusal_article) < reranked_articles.index(
        generic_form_article
    )
    assert reranked_articles.index(exact_refusal_article) < reranked_articles.index(
        generic_disclosure_article
    )


def test_chat_search_uses_query_expansion_and_keeps_article_29_candidate() -> None:
    question = "Когда страховщик может отказать в выплате?"

    gkrk_document_id = uuid4()
    ogpovts_document_id = uuid4()

    article_839 = make_result(
        document_id=gkrk_document_id,
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Страховщик вправе отказать в страховой выплате.",
        final_score=20.0,
        matched_by=["keyword", "vector"],
    )
    duplicate_article_839 = make_result(
        document_id=gkrk_document_id,
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Решение об отказе в страховой выплате принимается страховщиком.",
        final_score=18.0,
        matched_by=["vector"],
    )
    article_29 = make_result(
        document_id=ogpovts_document_id,
        document_title="ОГПОВТС",
        article_number="29",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Страховщик вправе полностью или частично отказать в страховой выплате.",
        final_score=14.0,
        matched_by=["keyword"],
    )
    generic_article = make_result(
        document_title="ГКРК Глава 40",
        article_number="825",
        article_title="Форма договора страхования",
        preview="Договор страхования заключается в письменной форме.",
        final_score=90.0,
        matched_by=["vector"],
    )

    class FakeRetrievalService(RetrievalService):
        def __init__(self) -> None:
            self.queries: list[str] = []

        def search(self, db, *, query: str, limit: int):
            self.queries.append(query)

            if query == question:
                return [generic_article, article_839, duplicate_article_839]

            if query == "Основания освобождения страховщика от осуществления страховой выплаты":
                return [article_29]

            return []

    fake_retrieval_service = FakeRetrievalService()
    service = ChatRetrievalService(retrieval_service=fake_retrieval_service)

    results = service.search(db=object(), query=question, limit=5)
    article_numbers = [item.result.article_number for item in results]

    assert "Основания освобождения страховщика от осуществления страховой выплаты" in (
        fake_retrieval_service.queries
    )
    assert article_numbers[0] == "839"
    assert "29" in article_numbers
    assert article_numbers.count("839") == 1
    assert all(item.rank_position == index for index, item in enumerate(results, start=1))


def test_chat_search_deduplicates_same_document_article_sources() -> None:
    question = "Когда страховщик может отказать в выплате?"
    document_id = uuid4()

    first_chunk = make_result(
        document_id=document_id,
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Страховщик вправе отказать в страховой выплате.",
        final_score=20.0,
    )
    second_chunk = make_result(
        document_id=document_id,
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Решение об отказе в страховой выплате принимается страховщиком.",
        final_score=18.0,
    )
    article_29 = make_result(
        document_title="ОГПОВТС",
        article_number="29",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Страховщик вправе отказать в страховой выплате.",
        final_score=14.0,
    )

    class FakeRetrievalService(RetrievalService):
        def search(self, db, *, query: str, limit: int):
            if query == question:
                return [first_chunk, second_chunk, article_29]

            return []

    service = ChatRetrievalService(retrieval_service=FakeRetrievalService())

    results = service.search(db=object(), query=question, limit=5)
    source_keys = [
        (item.result.document_id, item.result.article_number)
        for item in results
        if item.result.article_number
    ]

    assert source_keys.count((document_id, "839")) == 1
    assert [item.rank_position for item in results] == list(range(1, len(results) + 1))


def test_chat_reranker_preserves_source_metadata() -> None:
    service = ChatRetrievalService()
    result = make_result(
        document_title="ГКРК Глава 40",
        article_number="839",
        article_title="Основания освобождения страховщика от осуществления страховой выплаты",
        preview="Решение об отказе в страховой выплате.",
        matched_by=["keyword", "vector"],
    )

    reranked = service.rerank(query="Когда отказ в выплате?", results=[result])

    assert reranked[0].result.document_id == result.document_id
    assert reranked[0].result.document_title == result.document_title
    assert reranked[0].result.chunk_id == result.chunk_id
    assert reranked[0].result.article_number == result.article_number
    assert reranked[0].result.article_title == result.article_title
    assert reranked[0].result.chapter_title == result.chapter_title
    assert reranked[0].result.preview == result.preview
    assert reranked[0].result.matched_by == result.matched_by
    assert reranked[0].rank_position == 1
    assert reranked[0].chat_rank_score >= result.final_score


def test_chat_reranker_empty_results_returns_empty_list() -> None:
    service = ChatRetrievalService()

    assert service.rerank(query="Когда отказ?", results=[]) == []