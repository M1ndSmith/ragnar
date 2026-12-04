"""Upload response schema."""

from pydantic import Field

from app.schemas.base import BaseResponse


class DocumentUploadResponse(BaseResponse):
    """Response for a successful document upload.

    Attributes:
        filename: Sanitized file name that was indexed.
        chunks: Number of child chunks written to the corpus.
    """

    filename: str = Field(..., description="Sanitized file name that was indexed")
    chunks: int = Field(..., description="Number of child chunks written")
