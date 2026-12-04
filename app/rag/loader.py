"""Convert an uploaded file to Markdown.

MarkItDown runs with the process's own privileges. Callers pass bytes, never a
user-controlled filesystem path.
"""

import io
from pathlib import Path

from markitdown import MarkItDown


class EmptyDocumentError(ValueError):
    """Raised when a file converts to no usable text."""


def convert_to_markdown(file_bytes: bytes, filename: str) -> str:
    """Convert upload bytes to Markdown.

    Args:
        file_bytes: Raw file contents from the upload.
        filename: Basename used only to choose a converter from the extension.

    Returns:
        Markdown text. May be empty when the file has no extractable text.
    """
    extension = Path(filename).suffix.lower() or None
    result = MarkItDown().convert_stream(io.BytesIO(file_bytes), file_extension=extension)
    return result.markdown or ""
