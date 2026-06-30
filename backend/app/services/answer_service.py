from app.services.chat_retrieval_service import ChatRetrievalResult


NO_RESULTS_ANSWER = (
    "В загруженных и обработанных активных документах не найдены релевантные нормы "
    "по заданному вопросу.\n\n"
    "Ограничение:\n"
    "Ответ сформирован только на основе загруженных и обработанных документов. "
    "Это не является официальным юридическим заключением."
)


class AnswerService:
    def build_draft_answer(self, results: list[ChatRetrievalResult]) -> str:
        if not results:
            return NO_RESULTS_ANSWER

        lines = [
            "На основе загруженных документов найдены следующие нормы, которые могут относиться к вопросу.",
            "",
            "Краткий вывод:",
            (
                "В найденных источниках указаны нормы, связанные с заданным вопросом. "
                "Ниже приведены только найденные фрагменты из загруженных документов."
            ),
            "",
            "Найденные нормы:",
        ]

        for index, result in enumerate(results, start=1):
            source_title = self._format_source_title(result.result)
            lines.extend(
                [
                    f"{index}. {source_title}.",
                    f"   Фрагмент: {result.result.preview}",
                    "",
                ]
            )

        lines.extend(
            [
                "Ограничение:",
                (
                    "Ответ сформирован только на основе загруженных и обработанных документов. "
                    "Это не является официальным юридическим заключением."
                ),
            ]
        )

        return "\n".join(lines).strip()

    def build_sources(self, results: list[ChatRetrievalResult]) -> list[dict]:
        return [
            {
                "document_id": str(result.result.document_id),
                "document_title": result.result.document_title,
                "chunk_id": str(result.result.chunk_id),
                "article_number": result.result.article_number,
                "article_title": result.result.article_title,
                "chapter_title": result.result.chapter_title,
                "preview": result.result.preview,
                "final_score": result.result.final_score,
                "chat_rank_score": result.chat_rank_score,
                "rank_position": result.rank_position,
                "matched_by": result.result.matched_by,
            }
            for result in results
        ]

    def _format_source_title(self, result) -> str:
        parts = [result.document_title]
        if result.article_number:
            article = f"статья {result.article_number}"
            if result.article_title:
                article = f"{article}: {result.article_title}"
            parts.append(article)
        elif result.article_title:
            parts.append(result.article_title)

        return " — ".join(parts)
