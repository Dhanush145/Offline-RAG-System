
from app.services.document_processor import process_document
from app.services.chunking import split_text_into_chunks


PDF_PATH = "data/uploads/0cfeaf9c-4e63-4a41-847c-9cdb9de40ed5.pdf"


def main():

    pages = process_document(PDF_PATH)

    chunks = split_text_into_chunks(
        pages,
        chunk_size=800,
        overlap=150
    )

    print("\nTotal pages:", len(pages))
    print("Total chunks:", len(chunks))

    for chunk in chunks:

        print("\n-------------------------")
        print("Chunk ID:", chunk["chunk_id"])
        print("Page:", chunk["page"])
        print("Characters:", len(chunk["text"]))
        print("Text:", chunk["text"][:150])

    print("\n========== RAW EXTRACTED TEXT ==========\n")
    
    for page in pages:
        print(f"\nPAGE: {page['page']}")
        print(repr(page["text"][:3000]))

    
if __name__ == "__main__":
    main()



