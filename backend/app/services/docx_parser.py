import re
from pathlib import Path

from docx import Document


WHITESPACE_RE = re.compile(r"\s+")


class DocxParsingError(ValueError):
    pass


class DocxParser:
    def parse_paragraphs(self, file_path: Path) -> list[str]:
        try:
            document = Document(file_path)
        except Exception as exc:
            raise DocxParsingError(f"Could not parse DOCX file: {file_path}") from exc

        paragraphs: list[str] = []
        for paragraph in document.paragraphs:
            clean_text = self._normalize_text(paragraph.text)
            if clean_text:
                paragraphs.append(clean_text)

        if not paragraphs:
            raise DocxParsingError("DOCX file does not contain readable text.")

        return paragraphs

    def parse_text(self, file_path: Path) -> str:
        return "\n".join(self.parse_paragraphs(file_path))

    def _normalize_text(self, text: str) -> str:
        return WHITESPACE_RE.sub(" ", text).strip()
