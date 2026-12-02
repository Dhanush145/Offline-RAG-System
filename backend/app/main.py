
from fastapi import FastAPI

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
