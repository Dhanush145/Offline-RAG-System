
from sentence_transformers import SentenceTransformer
import numpy as np


class EmbeddingService:

    def __init__(self):
        self.model_name = "sentence-transformers/all-MiniLM-L6-v2"

        print("Loading MiniLM embedding model...")

        self.model = SentenceTransformer(self.model_name)

        self.embedding_dimension = self.model.get_sentence_embedding_dimension()

        print("MiniLM loaded successfully!")
        print("Embedding dimension:", self.embedding_dimension)

    def generate_embeddings(self, texts: list[str]) -> np.ndarray:
        """
        Convert text chunks into normalized embedding vectors.
        """

        if not texts:
            return np.empty(
                (0, self.embedding_dimension),
                dtype=np.float32
            )

        embeddings = self.model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=True
        )

        return np.ascontiguousarray(
            embeddings,
            dtype=np.float32
        )


# Shared model instance
embedding_service = EmbeddingService()
