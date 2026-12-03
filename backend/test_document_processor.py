
from app.services.document_processor import process_document

PDF_PATH = (
    "data/uploads/"
    "H.C. Verma - Concepts of Physics Volume 1 "
    "(2008, BHARATI BHAWAN).pdf"
)

TARGET_PAGES = [451, 455, 456, 458, 460]


def main():
    pages = process_document(PDF_PATH)

    for page in pages:
        if page["page"] not in TARGET_PAGES:
            continue

        print("\n" + "=" * 70)
        print("PAGE:", page["page"])
        print("=" * 70)

        for block in page["blocks"]:
            print("\nTEXT:", block["text"])
            print("FONT:", block.get("font_size"))
            print("BOLD:", block.get("is_bold"))
            print("POSITION:", block.get("bbox"))


if __name__ == "__main__":
    main()
