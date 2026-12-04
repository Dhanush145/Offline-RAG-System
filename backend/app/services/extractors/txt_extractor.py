
import re
from pathlib import Path


def normalize_text(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


def extract_txt(file_path: str) -> list[dict]:
    """Extract plain text while preserving paragraph boundaries."""

    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError(f"TXT not found: {path}")

    text = path.read_text(
        encoding="utf-8-sig",
        errors="replace",
    ).strip()

    if not text:
        return []

    blocks = []

    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = normalize_text(
            paragraph.replace("\n", " ")
        )

        if not paragraph:
            continue

        blocks.append({
            "text": paragraph,
            "source": "txt",
            "block_type": "paragraph",
            "is_heading": False,
        })

    return [{
        "page": None,
        "text": text,
        "blocks": blocks,
        "extraction_method": "native",
    }]
