"""Retrieval graph: embed the query, hybrid search, then expand parents.

The chat agent calls this from a tool. The result is context for that tool,
not a second generated answer.
"""

from langchain_core.documents import Document
from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph
from typing_extensions import TypedDict

from app.core.config import settings
from app.core.logging import logger
from app.rag.context import expand_parents, format_context
from app.rag.embeddings import build_embeddings, get_sparse_embeddings
from app.rag.store import get_document_store


class RetrieveState(TypedDict):
    """State for one knowledge search.

    ``embed_query`` fills the vectors, ``hybrid_search`` fills ``hits``, and
    ``expand_parents`` fills ``sections`` and ``context``.
    """

    query: str
    user_id: str
    dense_vector: list[float]
    sparse_indices: list[int]
    sparse_values: list[float]
    hits: list[Document]
    sections: list[str]
    context: str


async def embed_query(state: RetrieveState) -> dict[str, list[float] | list[int]]:
    """Embed the query with the dense model and local BM25.

    Args:
        state: Graph state containing the query and user id.

    Returns:
        Dense vector plus sparse indices and values.
    """
    dense = await build_embeddings().aembed_query(state["query"])
    sparse = await (await get_sparse_embeddings()).aembed_query(state["query"])
    logger.info("query_embedded", user_id=state["user_id"], dimensions=len(dense))
    return {
        "dense_vector": dense,
        "sparse_indices": list(sparse.indices),
        "sparse_values": list(sparse.values),
    }


async def hybrid_search(state: RetrieveState) -> dict[str, list[Document]]:
    """Search the caller's documents with dense and BM25 fusion.

    Args:
        state: Graph state containing query vectors and user id.

    Returns:
        Child hits restricted to ``user_id``.
    """
    hits = await (await get_document_store()).search(
        dense=state["dense_vector"],
        sparse_indices=state["sparse_indices"],
        sparse_values=state["sparse_values"],
        user_id=state["user_id"],
        k=settings.RAG_TOP_K,
    )
    logger.info("documents_retrieved", user_id=state["user_id"], hits=len(hits))
    return {"hits": hits}


async def expand_parent_sections(state: RetrieveState) -> dict[str, list[str] | str]:
    """Replace child hits with their parent sections.

    Args:
        state: Graph state containing child hits.

    Returns:
        Deduplicated parent sections and the tool text.
    """
    sections = expand_parents(state["hits"])
    return {"sections": sections, "context": format_context(sections)}


def build_retrieve_graph() -> CompiledStateGraph:
    """Compile the retrieval graph.

    Returns:
        Graph with ``embed_query`` → ``hybrid_search`` → ``expand_parents``.
    """
    builder = StateGraph(RetrieveState)
    builder.add_node("embed_query", embed_query)
    builder.add_node("hybrid_search", hybrid_search)
    builder.add_node("expand_parents", expand_parent_sections)
    builder.set_entry_point("embed_query")
    builder.add_edge("embed_query", "hybrid_search")
    builder.add_edge("hybrid_search", "expand_parents")
    builder.add_edge("expand_parents", END)
    return builder.compile(name="document-retrieve")


_graph: CompiledStateGraph | None = None


def get_retrieve_graph() -> CompiledStateGraph:
    """Return the shared compiled retrieval graph.

    Returns:
        Compiled retrieval graph.
    """
    global _graph
    if _graph is None:
        _graph = build_retrieve_graph()
    return _graph


async def retrieve_document_context(query: str, user_id: str) -> str:
    """Run retrieval and return the parent-section text.

    Args:
        query: Search text from the chat model.
        user_id: Session user id. Hits from other users are excluded.

    Returns:
        Parent sections, or a sentence when nothing matched.
    """
    result = await get_retrieve_graph().ainvoke(
        {
            "query": query,
            "user_id": user_id,
            "dense_vector": [],
            "sparse_indices": [],
            "sparse_values": [],
            "hits": [],
            "sections": [],
            "context": "",
        }
    )
    return str(result["context"])
