
from pathlib import Path

from app.services.extractors.pdf_extractor import extract_pdf
from app.services.extractors.docx_extractor import extract_docx
from app.services.extractors.txt_extractor import extract_txt


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def process_document(file_path: str) -> list[dict]:
    """
    Detect document format and delegate extraction
    to the appropriate extractor.

    All extractors return a consistent page structure.
    """

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(
            f"Document not found: {path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported document format: {extension}"
        )

    if extension == ".pdf":
        return extract_pdf(str(path))

    if extension == ".docx":
        return extract_docx(str(path))

    if extension == ".txt":
        return extract_txt(str(path))

    raise ValueError("Unable to process document")
