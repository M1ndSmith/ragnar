"""Linear ingestion graph: convert, chunk, then upsert.

Started by the upload route. It does not share state or a checkpointer with chat.
"""

import asyncio

from langchain_core.documents import Document
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import RetryPolicy
from typing_extensions import TypedDict

from app.core.logging import logger
from app.rag.chunker import chunk_markdown
from app.rag.loader import EmptyDocumentError, convert_to_markdown
from app.rag.store import get_document_store


class IngestState(TypedDict):
    """State for one file upload.

    Later nodes fill ``markdown``, ``chunks``, and ``upserted``. The upload
    starts those three empty.
    """

    file_bytes: bytes
    filename: str
    user_id: str
    markdown: str
    chunks: list[Document]
    upserted: int


async def convert(state: IngestState) -> dict[str, str]:
    """Convert upload bytes to Markdown.

    MarkItDown runs in a worker thread so a large file does not block the API.

    Args:
        state: Graph state containing ``file_bytes`` and ``filename``.

    Returns:
        Update with the markdown text.

    Raises:
        EmptyDocumentError: When the file has no extractable text.
    """
    markdown = await asyncio.to_thread(convert_to_markdown, state["file_bytes"], state["filename"])
    if not markdown.strip():
        raise EmptyDocumentError("The file did not contain any text")
    logger.info("document_converted", filename=state["filename"], characters=len(markdown))
    return {"markdown": markdown}


async def chunk(state: IngestState) -> dict[str, list[Document]]:
    """Split the markdown into parent-child chunks.

    Args:
        state: Graph state containing markdown, filename, and user id.

    Returns:
        Update with the child documents.

    Raises:
        EmptyDocumentError: When chunking produces nothing to index.
    """
    chunks = chunk_markdown(state["markdown"], source=state["filename"], user_id=state["user_id"])
    if not chunks:
        raise EmptyDocumentError("The file did not contain any text")
    logger.info("document_chunked", filename=state["filename"], chunks=len(chunks))
    return {"chunks": chunks}


async def upsert(state: IngestState) -> dict[str, int]:
    """Embed child chunks and write them to Qdrant.

    Args:
        state: Graph state containing the chunks.

    Returns:
        Update with the number of points written.
    """
    count = await (await get_document_store()).add(state["chunks"])
    logger.info(
        "documents_upserted",
        filename=state["filename"],
        user_id=state["user_id"],
        chunks=count,
    )
    return {"upserted": count}


def build_ingest_graph() -> CompiledStateGraph:
    """Compile the ingestion graph.

    Returns:
        Graph with ``convert`` → ``chunk`` → ``upsert``. Upsert retries three times.
    """
    builder = StateGraph(IngestState)
    builder.add_node("convert", convert)
    builder.add_node("chunk", chunk)
    builder.add_node("upsert", upsert, retry_policy=RetryPolicy(max_attempts=3))
    builder.set_entry_point("convert")
    builder.add_edge("convert", "chunk")
    builder.add_edge("chunk", "upsert")
    builder.add_edge("upsert", END)
    return builder.compile(name="document-ingest")


_graph: CompiledStateGraph | None = None


def get_ingest_graph() -> CompiledStateGraph:
    """Return the shared compiled ingestion graph.

    Returns:
        Compiled ingestion graph.
    """
    global _graph
    if _graph is None:
        _graph = build_ingest_graph()
    return _graph


async def ingest_document(file_bytes: bytes, filename: str, user_id: str) -> int:
    """Run the ingestion graph for one upload.

    Args:
        file_bytes: Raw file contents.
        filename: Sanitized basename.
        user_id: Session user id stored on every chunk.

    Returns:
        Number of child chunks written.
    """
    result = await get_ingest_graph().ainvoke(
        {
            "file_bytes": file_bytes,
            "filename": filename,
            "user_id": user_id,
            "markdown": "",
            "chunks": [],
            "upserted": 0,
        }
    )
    return int(result["upserted"])
