
import pymupdf
from docx import Document
from pathlib import Path


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def extract_pdf(file_path: str) -> list[dict]:
    """Extract text from PDF while preserving page numbers."""

    pages = []

    pdf = pymupdf.open(file_path)

    try:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()

            if text:
                pages.append({
                    "page": page_number,
                    "text": text
                })
    finally:
        pdf.close()

    return pages


def extract_docx(file_path: str) -> list[dict]:
    """Extract paragraphs from DOCX."""

    document = Document(file_path)

    text = "\n".join(
        paragraph.text
        for paragraph in document.paragraphs
        if paragraph.text.strip()
    )

    if not text:
        return []

    return [{
        "page": None,
        "text": text
    }]


def extract_txt(file_path: str) -> list[dict]:
    """Extract text from TXT."""

    path = Path(file_path)

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    ).strip()

    if not text:
        return []

    return [{
        "page": None,
        "text": text
    }]


def process_document(file_path: str) -> list[dict]:
    """Select the correct extraction method."""

    extension = Path(file_path).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    if extension == ".pdf":
        return extract_pdf(file_path)

    elif extension == ".docx":
        return extract_docx(file_path)

    elif extension == ".txt":
        return extract_txt(file_path)

    return []
