
from fastapi import FastAPI

from app.routes.upload import router as upload_router
from app.routes.search import router as search_router
from app.routes.ask import router as ask_router

app = FastAPI(
    title="Offline RAG System",
    description="Privacy-first local document intelligence platform",
    version="1.0.0"
)


@app.get("/")
def home():
    return {
        "message": "Offline RAG System API is running",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


# Register document upload routes
app.include_router(upload_router)
#search router
app.include_router(search_router)
#question router
app.include_router(ask_router)