
from app.services.document_processor import process_document
from app.services.chunking import (
    extract_document_blocks,
    split_text_into_chunks
)


PDF_PATH = "data/uploads/H.C. Verma - Concepts of Physics Volume 1 (2008, BHARATI BHAWAN).pdf"


def main():

    # Step 1: Extract document
    pages = process_document(PDF_PATH)

    inspect_page_layout(pages, 471)
    
    # Step 2: Detect document blocks
    blocks = extract_document_blocks(pages)

    print("\n========== DETECTED DOCUMENT BLOCKS ==========\n")

    for index, block in enumerate(blocks):

        print(f"Block: {index}")
        print("Page:", block["page"])
        print("Heading:", block["heading"])
        print("Paragraphs:", len(block["paragraphs"]))
        print("-" * 60)

    # Step 3: Generate chunks
    chunks = split_text_into_chunks(
        pages,
        chunk_size=800,
        overlap=150
    )

    print("\n========== GENERATED CHUNKS ==========\n")

    print("Total pages:", len(pages))
    print("Total blocks:", len(blocks))
    print("Total chunks:", len(chunks))

    # Step 4: Display chunks
    for chunk in chunks:

        print("\n-------------------------")

        print("Chunk ID:", chunk["chunk_id"])
        print("Page:", chunk["page"])
        print("Heading:", chunk["section_title"])
        print("Characters:", len(chunk["text"]))
        print("Text:", chunk["text"][:300])


def inspect_page_layout(pages, target_page):

    for page in pages:

        if page.get("page") != target_page:
            continue

        print(f"\n========== PAGE {target_page} BLOCK LAYOUT ==========\n")

        for i, block in enumerate(page.get("blocks", [])):

            bbox = block.get("bbox", [])

            print(f"\nBlock {i}")
            print("X0:", bbox[0] if bbox else None)
            print("Y0:", bbox[1] if bbox else None)
            print("X1:", bbox[2] if bbox else None)
            print("Y1:", bbox[3] if bbox else None)
            print("Text:", block.get("text", "")[:180])
            print("-" * 50)



if __name__ == "__main__":
    main()
