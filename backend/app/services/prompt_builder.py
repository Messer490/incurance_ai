from __future__ import annotations

from dataclasses import dataclass
from typing import Any


SYSTEM_PROMPT = """\
Ты внутренний юридический ассистент страховой компании в Казахстане.

Правила:
- Отвечай только на основе предоставленных источников.
- Не придумывай нормы, статьи, обязанности, исключения или сроки.
- Если источников недостаточно, прямо скажи, что ответ не найден в загруженных активных документах.
- Всегда указывай источники: документ, статью и название статьи, если они есть.
- Отделяй краткий вывод от перечня найденных норм.
- Пиши на русском языке.
- Не представляй ответ как официальное юридическое заключение.
""".strip()


@dataclass(frozen=True)
class PromptBundle:
    system_prompt: str
    user_prompt: str


class LegalPromptBuilder:
    def build(self, *, question: str, sources: list[dict[str, Any]]) -> PromptBundle:
        return PromptBundle(
            system_prompt=self.build_system_prompt(),
            user_prompt=self.build_user_prompt(question=question, sources=sources),
        )

    def build_system_prompt(self) -> str:
        return SYSTEM_PROMPT

    def build_user_prompt(self, *, question: str, sources: list[dict[str, Any]]) -> str:
        normalized_question = question.strip()
        lines = [
            f"Вопрос сотрудника: {normalized_question}",
            "",
            "Используй только следующие источники:",
        ]

        if not sources:
            lines.append("Источники не найдены.")
        else:
            for index, source in enumerate(sources, start=1):
                lines.extend(self._format_source(index=index, source=source))

        lines.extend(
            [
                "",
                "Сформируй ответ в формате:",
                "1. Краткий вывод.",
                "2. Найденные нормы со ссылками на источники.",
                "3. Ограничение о том, что ответ основан только на загруженных документах.",
            ]
        )
        return "\n".join(lines).strip()

    def _format_source(self, *, index: int, source: dict[str, Any]) -> list[str]:
        article_parts = []
        if source.get("article_number"):
            article_parts.append(f"статья {source['article_number']}")
        if source.get("article_title"):
            article_parts.append(str(source["article_title"]))

        article = ": ".join(article_parts) if article_parts else "статья не указана"
        chapter = source.get("chapter_title") or "глава не указана"
        preview = " ".join(str(source.get("preview") or "").split())

        return [
            "",
            f"[Источник {index}]",
            f"Документ: {source.get('document_title') or 'документ не указан'}",
            f"Глава: {chapter}",
            f"Норма: {article}",
            f"Фрагмент: {preview}",
        ]
