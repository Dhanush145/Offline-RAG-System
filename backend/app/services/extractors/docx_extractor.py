
from pathlib import Path

from docx import Document
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.oxml.text.paragraph import CT_P
from docx.oxml.table import CT_Tbl


def normalize_text(text: str) -> str:
    return " ".join(text.split())


def extract_docx(file_path: str) -> list[dict]:
    """Extract DOCX paragraphs and tables in document order."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"DOCX not found: {path}")

    document = Document(path)

    blocks = []
    extracted_text = []

    for child in document.element.body.iterchildren():

        if isinstance(child, CT_P):
            paragraph = Paragraph(child, document)
            text = normalize_text(paragraph.text)

            if not text:
                continue

            style_name = (
                paragraph.style.name
                if paragraph.style
                else "Normal"
            )

            block = {
                "text": text,
                "source": "docx",
                "block_type": "paragraph",
                "style": style_name,
                "is_heading": style_name.lower().startswith("heading"),
            }

            blocks.append(block)
            extracted_text.append(text)

        elif isinstance(child, CT_Tbl):
            table = Table(child, document)

            rows = []
            table_text = []

            for row in table.rows:
                cells = [
                    normalize_text(cell.text)
                    for cell in row.cells
                ]

                rows.append(cells)
                table_text.append(" | ".join(cells))

            if not table_text:
                continue

            text = "\n".join(table_text)

            blocks.append({
                "text": text,
                "source": "docx",
                "block_type": "table",
                "rows": rows,
                "is_heading": False,
            })

            extracted_text.append(text)

    if not blocks:
        return []

    return [{
        "page": None,
        "text": "\n\n".join(extracted_text),
        "blocks": blocks,
        "extraction_method": "native",
    }]
