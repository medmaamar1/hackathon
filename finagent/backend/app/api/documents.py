"""
app/api/documents.py
Upload and ingest bank documents (PDFs) for the Explain agent.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.api.auth import get_current_user
from app.models.user import User
from app.rag.ingestion import DocumentIngester

router = APIRouter()
UPLOAD_DIR = Path("/tmp/finagent_uploads")
UPLOAD_DIR.mkdir(exist_ok=True)
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    # current_user: User = Depends(get_current_user),
):
    """
    Upload a bank document (PDF).
    The document is parsed, chunked, embedded, and stored in ChromaDB.
    Returns a document_id to reference in subsequent chat messages.
    """
    # Mock user for local testing
    from app.models.user import User
    mock_user = User(id=1, email="guest@example.com", name="Guest")

    if file.content_type not in ("application/pdf", "text/plain", "text/markdown"):
        raise HTTPException(status_code=415, detail="Only PDF, TXT, and MD files are supported")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File too large (max 10 MB)")

    document_id = str(uuid.uuid4())[:8]
    ingester = DocumentIngester()

    chunks_added = await ingester.ingest_bytes(
        data=content,
        filename=file.filename or "upload.pdf",
        metadata={
            "document_id": document_id,
            "user_id": str(mock_user.id),
            "original_filename": file.filename,
        },
    )

    return {
        "document_id": document_id,
        "filename": file.filename,
        "chunks_indexed": chunks_added,
        "message": f"Document ready. Reference it in your chat message with document_id='{document_id}'",
    }
