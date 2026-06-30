from pathlib import Path


DOCX_EXTENSION = ".docx"
DOCX_MAGIC_BYTES = b"PK"
ALLOWED_DOCX_CONTENT_TYPES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/octet-stream",
    "application/zip",
}


class FileValidationError(ValueError):
    pass


def validate_docx_file_name(file_name: str | None) -> str:
    if not file_name:
        raise FileValidationError("Uploaded file must have a file name.")

    if "\x00" in file_name or "/" in file_name or "\\" in file_name:
        raise FileValidationError("Uploaded file name is not allowed.")

    path = Path(file_name)
    if path.name != file_name or path.suffix.lower() != DOCX_EXTENSION:
        raise FileValidationError("Only .docx files are allowed.")

    stem = path.stem.strip()
    if not stem or stem in {".", ".."}:
        raise FileValidationError("Uploaded file name is not allowed.")

    return file_name


def validate_docx_content_type(content_type: str | None) -> None:
    if content_type and content_type not in ALLOWED_DOCX_CONTENT_TYPES:
        raise FileValidationError("Uploaded file content type is not allowed.")


def validate_docx_header(header: bytes) -> None:
    if not header:
        raise FileValidationError("Uploaded file is empty.")

    if not header.startswith(DOCX_MAGIC_BYTES):
        raise FileValidationError("Uploaded file does not look like a valid .docx file.")


def derive_title_from_file_name(file_name: str) -> str:
    return Path(file_name).stem.strip()
