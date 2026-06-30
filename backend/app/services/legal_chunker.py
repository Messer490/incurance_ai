from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from typing import Any


ARTICLE_RE = re.compile(r"^\s*Статья\s+(?P<number>\d+(?:-\d+)?)\.\s*(?P<title>.*)$", re.IGNORECASE)
CHAPTER_RE = re.compile(r"^\s*Глава\s+\d+[\w\W]*$", re.IGNORECASE)
DEFAULT_MAX_CHUNK_LENGTH = 3500


@dataclass(frozen=True)
class LegalChunkData:
    chunk_index: int
    chapter_title: str | None
    article_number: str | None
    article_title: str | None
    clause_number: str | None
    text: str
    text_hash: str
    chunk_metadata: dict[str, Any]


@dataclass
class ArticleBlock:
    chapter_title: str | None
    article_number: str
    article_title: str | None
    paragraphs: list[str]


class LegalChunker:
    def __init__(self, max_chunk_length: int = DEFAULT_MAX_CHUNK_LENGTH) -> None:
        self.max_chunk_length = max_chunk_length

    def chunk(self, paragraphs: list[str]) -> list[LegalChunkData]:
        clean_paragraphs = [paragraph.strip() for paragraph in paragraphs if paragraph.strip()]
        if not clean_paragraphs:
            return []

        articles = self._collect_article_blocks(clean_paragraphs)
        if articles:
            return self._chunks_from_articles(articles)

        return self._fallback_paragraph_chunks(clean_paragraphs)

    def _collect_article_blocks(self, paragraphs: list[str]) -> list[ArticleBlock]:
        current_chapter: str | None = None
        current_article: ArticleBlock | None = None
        articles: list[ArticleBlock] = []

        for paragraph in paragraphs:
            if CHAPTER_RE.match(paragraph):
                if current_article is not None:
                    articles.append(current_article)
                    current_article = None
                current_chapter = paragraph
                continue

            article_match = ARTICLE_RE.match(paragraph)
            if article_match:
                if current_article is not None:
                    articles.append(current_article)

                article_title = article_match.group("title").strip() or None
                current_article = ArticleBlock(
                    chapter_title=current_chapter,
                    article_number=article_match.group("number"),
                    article_title=article_title,
                    paragraphs=[paragraph],
                )
                continue

            if current_article is not None:
                current_article.paragraphs.append(paragraph)
            elif current_chapter is not None:
                current_chapter = f"{current_chapter} {paragraph}"

        if current_article is not None:
            articles.append(current_article)

        return articles

    def _chunks_from_articles(self, articles: list[ArticleBlock]) -> list[LegalChunkData]:
        chunks: list[LegalChunkData] = []

        for article in articles:
            parts = self._split_paragraphs(article.paragraphs)
            total_parts = len(parts)

            for part_index, part_paragraphs in enumerate(parts, start=1):
                chunk_type = "article" if total_parts == 1 else "article_part"
                chunks.append(
                    self._build_chunk(
                        chunk_index=len(chunks),
                        chapter_title=article.chapter_title,
                        article_number=article.article_number,
                        article_title=article.article_title,
                        text="\n".join(part_paragraphs),
                        chunk_type=chunk_type,
                        part=part_index,
                        total_parts=total_parts,
                    )
                )

        return chunks

    def _fallback_paragraph_chunks(self, paragraphs: list[str]) -> list[LegalChunkData]:
        chunks: list[LegalChunkData] = []
        for part_index, part_paragraphs in enumerate(self._split_paragraphs(paragraphs), start=1):
            chunks.append(
                self._build_chunk(
                    chunk_index=len(chunks),
                    chapter_title=None,
                    article_number=None,
                    article_title=None,
                    text="\n".join(part_paragraphs),
                    chunk_type="paragraph",
                    part=part_index,
                    total_parts=None,
                )
            )

        return chunks

    def _split_paragraphs(self, paragraphs: list[str]) -> list[list[str]]:
        parts: list[list[str]] = []
        current_part: list[str] = []
        current_length = 0

        for paragraph in paragraphs:
            if len(paragraph) > self.max_chunk_length:
                if current_part:
                    parts.append(current_part)
                    current_part = []
                    current_length = 0
                parts.extend([[part] for part in self._split_long_text(paragraph)])
                continue

            next_length = current_length + len(paragraph) + (1 if current_part else 0)
            if current_part and next_length > self.max_chunk_length:
                parts.append(current_part)
                current_part = [paragraph]
                current_length = len(paragraph)
            else:
                current_part.append(paragraph)
                current_length = next_length

        if current_part:
            parts.append(current_part)

        return parts

    def _split_long_text(self, text: str) -> list[str]:
        return [
            text[index : index + self.max_chunk_length]
            for index in range(0, len(text), self.max_chunk_length)
        ]

    def _build_chunk(
        self,
        *,
        chunk_index: int,
        chapter_title: str | None,
        article_number: str | None,
        article_title: str | None,
        text: str,
        chunk_type: str,
        part: int,
        total_parts: int | None,
    ) -> LegalChunkData:
        metadata: dict[str, Any] = {
            "source": "docx",
            "chunk_type": chunk_type,
            "part": part,
            "max_chunk_length": self.max_chunk_length,
        }
        if total_parts is not None:
            metadata["total_parts"] = total_parts

        return LegalChunkData(
            chunk_index=chunk_index,
            chapter_title=chapter_title,
            article_number=article_number,
            article_title=article_title,
            clause_number=None,
            text=text,
            text_hash=hashlib.sha256(text.encode("utf-8")).hexdigest(),
            chunk_metadata=metadata,
        )
