
from pathlib import Path

import pymupdf


def extract_pdf_page_blocks(page) -> list[dict]:
    """Extract text blocks and layout metadata from one PDF page."""

    extracted = page.get_text("dict", sort=True)
    blocks = []

    for block in extracted.get("blocks", []):
        if block.get("type") != 0:
            continue

        lines = []
        font_sizes = []
        is_bold = False

        for line in block.get("lines", []):
            spans = []

            for span in line.get("spans", []):
                span_text = span.get("text", "")

                if not span_text:
                    continue

                spans.append(span_text)

                if span_text.strip():
                    font_sizes.append(span.get("size", 0))

                font_name = span.get("font", "").lower()

                if span.get("flags", 0) & 16 or "bold" in font_name:
                    is_bold = True

            line_text = "".join(spans).strip()

            if line_text:
                lines.append(line_text)

        block_text = "\n".join(lines).strip()

        if not block_text:
            continue

        blocks.append({
            "text": block_text,
            "font_size": max(font_sizes) if font_sizes else None,
            "is_bold": is_bold,
            "bbox": block.get("bbox"),
            "source": "pdf_text",
            "block_type": "paragraph",
            "page_width": page.rect.width,
            "page_height": page.rect.height,
        })

    return blocks


def perform_ocr(page, dpi: int = 300) -> list[dict]:
    """Extract text from a scanned PDF page using local Tesseract OCR."""

    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError(
            "OCR dependencies are missing. Install pytesseract and Pillow."
        ) from exc

    import os

    tesseract_path = os.getenv("TESSERACT_CMD")

    if tesseract_path:
        pytesseract.pytesseract.tesseract_cmd = tesseract_path

    zoom = dpi / 72
    matrix = pymupdf.Matrix(zoom, zoom)

    pixmap = page.get_pixmap(
        matrix=matrix,
        colorspace=pymupdf.csGRAY,
        alpha=False,
    )

    image = Image.frombytes(
        "L",
        [pixmap.width, pixmap.height],
        pixmap.samples,
    )

    data = pytesseract.image_to_data(
        image,
        output_type=pytesseract.Output.DICT,
        config="--psm 3",
    )

    grouped_lines = {}

    for i, word in enumerate(data["text"]):
        word = word.strip()

        if not word:
            continue

        try:
            confidence = float(data["conf"][i])
        except (ValueError, TypeError):
            continue

        if confidence < 30:
            continue

        key = (
            data["block_num"][i],
            data["par_num"][i],
            data["line_num"][i],
        )

        grouped_lines.setdefault(key, []).append({
            "word": word,
            "x": data["left"][i],
            "y": data["top"][i],
            "right": data["left"][i] + data["width"][i],
            "bottom": data["top"][i] + data["height"][i],
        })

    blocks = []

    for words in grouped_lines.values():
        text = " ".join(item["word"] for item in words)

        x0 = min(item["x"] for item in words) / zoom
        y0 = min(item["y"] for item in words) / zoom
        x1 = max(item["right"] for item in words) / zoom
        y1 = max(item["bottom"] for item in words) / zoom

        blocks.append({
            "text": text,
            "font_size": None,
            "is_bold": False,
            "bbox": (x0, y0, x1, y1),
            "source": "ocr",
            "block_type": "paragraph",
            "page_width": page.rect.width,
            "page_height": page.rect.height,
        })

    return blocks


def extract_pdf(file_path: str) -> list[dict]:
    """Extract all PDF pages using native extraction and OCR fallback."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"PDF not found: {path}")

    pages = []

    with pymupdf.open(path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            blocks = extract_pdf_page_blocks(page)

            native_text = "\n\n".join(
                block["text"] for block in blocks
            ).strip()

            extraction_method = "native"

            # OCR fallback for pages with insufficient native text.
            if len(native_text) < 20:
                try:
                    ocr_blocks = perform_ocr(page)

                    if ocr_blocks:
                        blocks = ocr_blocks
                        extraction_method = "ocr"

                except (RuntimeError, Exception) as exc:
                    # Preserve native extraction even if OCR is unavailable.
                    print(f"OCR skipped on page {page_number}: {exc}")

            page_text = "\n\n".join(
                block["text"] for block in blocks
            ).strip()

            pages.append({
                "page": page_number,
                "text": page_text,
                "blocks": blocks,
                "extraction_method": extraction_method,
            })

    return pages
