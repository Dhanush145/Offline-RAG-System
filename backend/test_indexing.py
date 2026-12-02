
from pathlib import Path

from app.services.document_processor import process_document
from app.services.chunking import split_text_into_chunks
from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store


DOCUMENT_ID = "0cfeaf9c-4e63-4a41-847c-9cdb9de40ed5"

UPLOAD_DIR = Path("data/uploads")

def main():

    # 1. Locate uploaded document
    files = list(UPLOAD_DIR.glob(f"{DOCUMENT_ID}.*"))

    if not files:
        print("Uploaded PDF not found!")
        return

    file_path = files[0]

    print("\nDocument:", file_path.name)

    # 2. Extract document text
    pages = process_document(str(file_path))

    print("Pages extracted:", len(pages))

    # 3. Generate chunks
    chunks = split_text_into_chunks(
        pages,
        chunk_size=800,
        overlap=150
    )

    print("Chunks generated:", len(chunks))

    # 4. Generate embeddings and index if new
    already_indexed = any(
        item["document_id"] == DOCUMENT_ID
        for item in vector_store.metadata
    )

    if not already_indexed:

        texts = [chunk["text"] for chunk in chunks]

        embeddings = embedding_service.generate_embeddings(texts)

        print("Embedding shape:", embeddings.shape)

        vector_store.add_documents(
            embeddings=embeddings,
            chunks=chunks,
            document_id=DOCUMENT_ID,
            filename="DA_GATE2027_Syllabus (1).pdf"
        )

        print("Document indexed successfully!")

    else:
        print("Document already indexed. Skipping insertion.")

    # 5. Test semantic search
    query = "What topics are included in machine learning?"

    query_embedding = embedding_service.generate_embeddings(
        [query]
    )

    results = vector_store.search(
        query_embedding,
        top_k=3
    )

    print("\nQuery:", query)
    print("\nRetrieved Results:")

    for result in results:

        print("\n-------------------------")
        print("Document:", result["filename"])
        print("Page:", result["page"])
        print("Similarity:", round(result["similarity"], 4))
        print("Text:", result["text"][:250])


if __name__ == "__main__":
    main()
