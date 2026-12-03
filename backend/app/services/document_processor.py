
import re
from pathlib import Path

import pymupdf
import pytesseract

from PIL import Image
from docx import Document


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}

# If Tesseract is not in your Windows PATH, uncomment and set this:
pytesseract.pytesseract.tesseract_cmd = (
      r"C:\Program Files\Tesseract-OCR\tesseract.exe"
  )


def normalize_text(text: str) -> str:
    """Normalize whitespace without removing paragraph boundaries."""
    return re.sub(r"[ \t]+", " ", text).strip()


def extract_pdf_page_blocks(page) -> list[dict]:
    """
    Extract PDF text blocks with layout information.

    Each block retains font size, bold formatting and position.
    """

    extracted = page.get_text("dict", sort =True)
    blocks = []

    for block in extracted["blocks"]:

        # Ignore image blocks.
        if block.get("type") != 0:
            continue

        lines = []
        font_sizes = []
        is_bold = False

        for line in block.get("lines", []):

            line_text = ""

            for span in line.get("spans", []):

                span_text = span.get("text", "")

                if span_text:
                    line_text += span_text

                    if span_text.strip():
                        font_sizes.append(span.get("size", 0))

                    # PyMuPDF flag bit 4 indicates bold.
                    if span.get("flags", 0) & 16:
                        is_bold = True

            line_text = normalize_text(line_text)

            if line_text:
                lines.append(line_text)

        block_text = "\n".join(lines).strip()

        if not block_text:
            continue

        blocks.append({
            "text": block_text,
            "font_size": (
                max(font_sizes) if font_sizes else None
            ),
            "is_bold": is_bold,
            "bbox": block.get("bbox"),
            "source": "pdf_text",
            "page_width": page.rect.width,
            "page_height": page.rect.height
        })

    return blocks


def perform_ocr(page, dpi: int = 300) -> list[dict]:
    """
    Run local Tesseract OCR on a PDF page.
    """

    zoom = dpi / 72

    matrix = pymupdf.Matrix(zoom, zoom)

    pixmap = page.get_pixmap(
        matrix=matrix,
        colorspace=pymupdf.csGRAY,
        alpha=False
    )

    image = Image.frombytes(
        "L",
        [pixmap.width, pixmap.height],
        pixmap.samples
    )

    ocr_data = pytesseract.image_to_data(
        image,
        output_type=pytesseract.Output.DICT,
        config="--psm 3"
    )

    # Group OCR words into lines.
    lines = {}

    for index, word in enumerate(ocr_data["text"]):

        word = word.strip()

        if not word:
            continue

        confidence = ocr_data["conf"][index]

        try:
            confidence = float(confidence)
        except (ValueError, TypeError):
            continue

        if confidence < 30:
            continue

        key = (
            ocr_data["block_num"][index],
            ocr_data["par_num"][index],
            ocr_data["line_num"][index]
        )

        lines.setdefault(key, []).append(word)

    text_lines = [
        " ".join(words)
        for words in lines.values()
    ]

    text = "\n".join(text_lines).strip()

    if not text:
        return []

    return [{
        "text": text,
        "font_size": None,
        "is_bold": False,
        "bbox": None,
        "source": "ocr"
    }]


def extract_pdf(file_path: str) -> list[dict]:
    """
    Extract PDF text with layout metadata.
    Automatically applies OCR to pages with insufficient text.
    """

    pages = []

    pdf = pymupdf.open(file_path)

    try:

        for page_number, page in enumerate(pdf, start=1):

            blocks = extract_pdf_page_blocks(page)

            native_text = "\n\n".join(
                block["text"] for block in blocks
            ).strip()

            # Check whether the page has enough native text.
            

            used_ocr = False

            if len(native_text.strip()) < 20:

                ocr_blocks = perform_ocr(page)

                if ocr_blocks:
                    blocks = ocr_blocks
                    used_ocr = True

            page_text = "\n\n".join(
                block["text"] for block in blocks
            ).strip()

            if page_text:

                pages.append({
                    "page": page_number,
                    "text": page_text,
                    "blocks": blocks,
                    "extraction_method": (
                        "ocr" if used_ocr else "native"
                    )
                })

    finally:
        pdf.close()

    return pages


def extract_docx(file_path: str) -> list[dict]:
    """
    Extract DOCX paragraphs while preserving heading styles.
    """

    document = Document(file_path)

    blocks = []
    paragraphs = []

    for paragraph in document.paragraphs:

        text = normalize_text(paragraph.text)

        if not text:
            continue

        style_name = (
            paragraph.style.name
            if paragraph.style
            else "Normal"
        )

        blocks.append({
            "text": text,
            "style": style_name,
            "is_heading": style_name.lower().startswith("heading"),
            "source": "docx"
        })

        paragraphs.append(text)

    if not paragraphs:
        return []

    return [{
        "page": None,
        "text": "\n\n".join(paragraphs),
        "blocks": blocks,
        "extraction_method": "native"
    }]


def extract_txt(file_path: str) -> list[dict]:
    """
    Extract TXT while preserving paragraph boundaries.
    """

    path = Path(file_path)

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    ).strip()

    if not text:
        return []

    blocks = []

    for paragraph in re.split(r"\n\s*\n", text):

        paragraph = normalize_text(
            paragraph.replace("\n", " ")
        )

        if paragraph:

            blocks.append({
                "text": paragraph,
                "source": "txt"
            })

    return [{
        "page": None,
        "text": text,
        "blocks": blocks,
        "extraction_method": "native"
    }]


def process_document(file_path: str) -> list[dict]:
    """Select the correct document extraction method."""

    extension = Path(file_path).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format")

    if extension == ".pdf":
        return extract_pdf(file_path)

    if extension == ".docx":
        return extract_docx(file_path)

    if extension == ".txt":
        return extract_txt(file_path)

    return []
