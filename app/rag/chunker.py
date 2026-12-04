"""Structure-aware parent-child chunking for Markdown.

A parent is one Markdown section. Children are smaller slices of that section
and are the only texts embedded. Retrieval expands a child hit back to its parent.
"""

import uuid

from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter, RecursiveCharacterTextSplitter

from app.core.config import settings

_HEADERS = [("#", "h1"), ("##", "h2"), ("###", "h3")]
_HEADER_KEYS = ("h1", "h2", "h3")


def chunk_markdown(markdown: str, *, source: str, user_id: str) -> list[Document]:
    """Split Markdown into child documents that point at their parent section.

    Args:
        markdown: Converted document text.
        source: Original filename stored on each chunk.
        user_id: Owner of the upload. Every chunk is tagged with it.

    Returns:
        Child documents. ``page_content`` is the embedded slice. Metadata holds
        ``parent_id``, ``parent_text``, ``user_id``, ``source``, and ``header_path``.
        A section already under the child size is one child whose parent is itself.
    """
    splitter = MarkdownHeaderTextSplitter(headers_to_split_on=_HEADERS, strip_headers=False)
    sections = splitter.split_text(markdown)
    if not sections and markdown.strip():
        sections = [Document(page_content=markdown, metadata={})]

    child_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.RAG_CHILD_CHUNK_SIZE,
        chunk_overlap=settings.RAG_CHILD_CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    batch = uuid.uuid4().hex
    chunks: list[Document] = []

    for index, section in enumerate(sections):
        parent_text = section.page_content.strip()
        if not parent_text:
            continue
        header_path = " > ".join(section.metadata[key] for key in _HEADER_KEYS if section.metadata.get(key))
        pieces = child_splitter.split_text(parent_text) or [parent_text]
        parent_id = f"{batch}:{index}"
        for piece in pieces:
            text = piece.strip()
            if not text:
                continue
            chunks.append(
                Document(
                    page_content=text,
                    metadata={
                        "parent_id": parent_id,
                        "parent_text": parent_text,
                        "user_id": user_id,
                        "source": source,
                        "header_path": header_path,
                    },
                )
            )
    return chunks
