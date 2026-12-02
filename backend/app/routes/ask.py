
import re

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store
from app.services.llm_service import llm_service


router = APIRouter(prefix="/api", tags=["Question Answering"])

# Initial threshold. We'll tune this using evaluation results.
MIN_SIMILARITY = 0.25


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)


@router.post("/ask")
def ask_question(request: AskRequest):

    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if vector_store.index.ntotal == 0:
        raise HTTPException(
            status_code=404,
            detail="No documents have been indexed."
        )

    try:
        # 1. Convert the question into an embedding
        query_embedding = embedding_service.generate_embeddings(
            [question]
        )

        # 2. Retrieve relevant chunks from FAISS
        retrieved_chunks = vector_store.search(
            query_embedding,
            top_k=request.top_k
        )

        # 3. Filter out weakly relevant chunks
        relevant_chunks = [
            chunk
            for chunk in retrieved_chunks
            if chunk["similarity"] >= MIN_SIMILARITY
        ]

        # 4. If nothing relevant was found, don't call the LLM
        if not relevant_chunks:
            return {
                "status": "success",
                "question": question,
                "answer": (
                    "The uploaded documents do not contain "
                    "sufficient relevant information to answer "
                    "this question."
                ),
                "citations": []
            }

        # 5. Generate an answer using only relevant chunks
        answer = llm_service.generate_answer(
            question=question,
            retrieved_chunks=relevant_chunks
        )

        # 6. Extract source numbers cited by the LLM
        cited_source_ids = {
            int(source_id)
            for source_id in re.findall(
                r"\[SOURCE\s+(\d+)\]",
                answer,
                flags=re.IGNORECASE
            )
        }

        # 7. Return only sources actually cited
        citations = []

        for index, chunk in enumerate(relevant_chunks, start=1):

            if index not in cited_source_ids:
                continue

            citations.append({
                "source_id": index,
                "document_id": chunk["document_id"],
                "filename": chunk["filename"],
                "page": chunk["page"],
                "chunk_id": chunk["chunk_id"],
                "similarity": chunk["similarity"],
                "excerpt": chunk["text"][:300]
            })

        return {
            "status": "success",
            "question": question,
            "answer": answer,
            "citations": citations
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Question answering failed: {str(error)}"
        )
