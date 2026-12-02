
import uuid
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.document_processor import process_document

router = APIRouter(prefix="/api", tags=["Documents"])

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20 MB


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    # Validate filename
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="Filename is required"
        )

    extension = Path(file.filename).suffix.lower()

    # Validate extension
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX and TXT files are supported"
        )

    # Read uploaded content
    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds 20 MB limit"
        )

    # Generate unique filename
    document_id = str(uuid.uuid4())

    safe_filename = f"{document_id}{extension}"
    file_path = UPLOAD_DIR / safe_filename

    try:
        # Save file locally
        file_path.write_bytes(content)

        # Extract document text
        extracted_pages = process_document(str(file_path))

        if not extracted_pages:
            raise HTTPException(
                status_code=422,
                detail="No readable text found in document"
            )

        total_characters = sum(
            len(page["text"])
            for page in extracted_pages
        )

        return {
            "status": "success",
            "document_id": document_id,
            "filename": file.filename,
            "file_type": extension,
            "total_pages": len(extracted_pages),
            "total_characters": total_characters,
            "pages": extracted_pages
        }

    except HTTPException:
        file_path.unlink(missing_ok=True)
        raise

    except Exception as error:
        file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )

    finally:
        await file.close()
