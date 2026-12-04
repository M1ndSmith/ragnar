"""Authenticated document upload.

Accepts one file, converts it, and indexes it for the signed-in user.
"""

from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    Request,
    UploadFile,
    status,
)

from app.api.v1.auth import get_current_session
from app.core.config import settings
from app.core.limiter import limiter
from app.core.logging import logger
from app.models.session import Session
from app.rag.ingest_graph import ingest_document
from app.rag.loader import EmptyDocumentError
from app.schemas.documents import DocumentUploadResponse

router = APIRouter()


@router.post("/documents", response_model=DocumentUploadResponse)
@limiter.limit(settings.RATE_LIMIT_ENDPOINTS["documents"][0])
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    session: Session = Depends(get_current_session),
):
    """Index one uploaded file for the current user.

    Args:
        request: The FastAPI request object for rate limiting.
        file: The uploaded document.
        session: The current session from the auth token.

    Returns:
        The sanitized filename and how many chunks were stored.

    Raises:
        HTTPException: When the file is empty, too large, or cannot be converted.
    """
    filename = Path(file.filename or "upload").name
    if filename in {"", ".", ".."}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename")

    payload = await file.read(settings.RAG_MAX_UPLOAD_BYTES + 1)
    if not payload:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")
    if len(payload) > settings.RAG_MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds the {settings.RAG_MAX_UPLOAD_BYTES} byte upload limit",
        )

    logger.info("document_upload_received", filename=filename, user_id=session.user_id, bytes=len(payload))
    try:
        chunks = await ingest_document(payload, filename, str(session.user_id))
    except EmptyDocumentError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("document_upload_failed", filename=filename, user_id=session.user_id, error=str(exc))
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to index the document")

    logger.info("document_upload_indexed", filename=filename, user_id=session.user_id, chunks=chunks)
    return DocumentUploadResponse(filename=filename, chunks=chunks)
