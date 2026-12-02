
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.embedding_service import embedding_service
from app.services.vector_store import vector_store

router = APIRouter(prefix="/api", tags=["Search"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=20)


@router.post("/search")
def search_documents(request: SearchRequest):

    query = request.query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty"
        )

    if vector_store.index.ntotal == 0:
        raise HTTPException(
            status_code=404,
            detail="No documents have been indexed yet"
        )

    try:
        # Step 1: Convert query into embedding
        query_embedding = embedding_service.generate_embeddings(
            [query]
        )

        # Step 2: Search FAISS
        results = vector_store.search(
            query_embedding,
            top_k=request.top_k
        )

        # Step 3: Return retrieved chunks
        return {
            "status": "success",
            "query": query,
            "total_results": len(results),
            "results": results
        }

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(error)}"
        )
