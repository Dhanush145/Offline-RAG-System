
import sys
from pathlib import Path

from app.services.document_processor import process_document


def test_document(file_path: str):
    print("\n" + "=" * 65)
    print("FILE:", file_path)
    print("=" * 65)

    pages = process_document(file_path)

    total_blocks = 0
    total_characters = 0
    total_tables = 0
    ocr_pages = 0

    for page in pages:
        blocks = page.get("blocks", [])

        total_blocks += len(blocks)
        total_characters += len(page.get("text", ""))

        total_tables += sum(
            block.get("block_type") == "table"
            for block in blocks
        )

        if page.get("extraction_method") == "ocr":
            ocr_pages += 1

    print("Pages/sections:", len(pages))
    print("Extracted blocks:", total_blocks)
    print("Characters:", total_characters)
    print("Tables:", total_tables)
    print("OCR pages:", ocr_pages)

    print("\nSample extracted content:")

    for page in pages[:2]:
        print("\nPage:", page.get("page"))

        for block in page.get("blocks", [])[:3]:
            print(
                "Type:",
                block.get("block_type"),
                "| Text:",
                block.get("text", "")[:250],
            )

    assert total_blocks > 0, "No content was extracted"

    print("\nRESULT: PASSED")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            'Usage: python test_extractors.py '
            '"data/uploads/document.pdf"'
        )
        sys.exit(1)

    for file_path in sys.argv[1:]:
        test_document(file_path)
