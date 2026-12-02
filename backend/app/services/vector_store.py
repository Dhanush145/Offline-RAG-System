
import json
from pathlib import Path

import faiss
import numpy as np


BACKEND_DIR = Path(__file__).resolve().parents[2]
INDEX_DIR = BACKEND_DIR / "data" / "indexes"

INDEX_DIR.mkdir(parents=True, exist_ok=True)

INDEX_PATH = INDEX_DIR / "documents.faiss"
METADATA_PATH = INDEX_DIR / "metadata.json"


class VectorStore:

    def __init__(self, dimension: int = 384):

        self.dimension = dimension
        self.index = faiss.IndexFlatIP(dimension)
        self.metadata = []

        self.load()

    def load(self):
        """Load existing index and metadata."""

        if INDEX_PATH.exists() and METADATA_PATH.exists():

            self.index = faiss.read_index(str(INDEX_PATH))

            with open(METADATA_PATH, "r", encoding="utf-8") as file:
                self.metadata = json.load(file)

            if self.index.d != self.dimension:
                raise ValueError("Embedding dimension mismatch")

            if self.index.ntotal != len(self.metadata):
                raise ValueError("FAISS index and metadata are inconsistent")

            print("Existing FAISS index loaded.")

    def add_documents(
        self,
        embeddings: np.ndarray,
        chunks: list[dict],
        document_id: str,
        filename: str
    ):
        """Add new document chunks to FAISS."""

        if not chunks:
            raise ValueError("No chunks provided")

        if embeddings.shape != (len(chunks), self.dimension):
            raise ValueError("Invalid embedding dimensions")

        existing_ids = {
            item["document_id"]
            for item in self.metadata
        }

        if document_id in existing_ids:
            raise ValueError("Document already indexed")

        embeddings = np.ascontiguousarray(
            embeddings,
            dtype=np.float32
        )

        self.index.add(embeddings)

        for chunk in chunks:

            self.metadata.append({
                "document_id": document_id,
                "filename": filename,
                "chunk_id": chunk["chunk_id"],
                "page": chunk["page"],
                "text": chunk["text"],
                "start_char": chunk.get("start_char"),
                "end_char": chunk.get("end_char")
            })

        self.save()

    def save(self):
        """Persist FAISS index and metadata."""

        faiss.write_index(self.index, str(INDEX_PATH))

        with open(METADATA_PATH, "w", encoding="utf-8") as file:
            json.dump(
                self.metadata,
                file,
                ensure_ascii=False,
                indent=4
            )

        print("FAISS index and metadata saved.")

    def search(self, query_embedding: np.ndarray, top_k: int = 5):
        """Search for the most similar document chunks."""

        if self.index.ntotal == 0:
            return []

        query_embedding = np.ascontiguousarray(
            query_embedding.reshape(1, -1),
            dtype=np.float32
        )

        scores, indices = self.index.search(
            query_embedding,
            min(top_k, self.index.ntotal)
        )

        results = []

        for score, index_id in zip(scores[0], indices[0]):

            if index_id == -1:
                continue

            result = self.metadata[int(index_id)].copy()
            result["similarity"] = float(score)

            results.append(result)

        return results


# Shared vector store instance
vector_store = VectorStore()
