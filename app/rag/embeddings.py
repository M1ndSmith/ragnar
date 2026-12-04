"""Dense and sparse embeddings for the document corpus.

Dense embeddings use the provider already detected for long-term memory.
Sparse BM25 embeddings are local and do not use that API key.
"""

import asyncio
from typing import Any

from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import FastEmbedSparse

from app.core.config import settings

_embeddings: OpenAIEmbeddings | None = None
_sparse: FastEmbedSparse | None = None


def _with_input_type(model: str, kwargs: dict[str, Any], input_type: str) -> dict[str, Any]:
    """Add NVIDIA's required ``input_type`` for Nemotron 3.5 embedders.

    Args:
        model: Embedding model id.
        kwargs: Arguments forwarded to the embeddings API.
        input_type: ``passage`` for documents or ``query`` for a question.

    Returns:
        The same arguments, with ``input_type`` set when this model requires it.
    """
    if "nemotron-3.5-embed" not in model:
        return kwargs
    extra = dict(kwargs.get("extra_body") or {})
    extra.setdefault("input_type", input_type)
    return {**kwargs, "extra_body": extra}


class _InputTypedEmbeddings(OpenAIEmbeddings):
    """Embeddings client that sets passage and query types for Nemotron 3.5."""

    def embed_documents(self, texts: list[str], chunk_size: int | None = None, **kwargs: Any) -> list[list[float]]:
        """Embed document chunks as passages."""
        kwargs = _with_input_type(self.model, kwargs, "passage")
        return super().embed_documents(texts, chunk_size=chunk_size, **kwargs)

    def embed_query(self, text: str, **kwargs: Any) -> list[float]:
        """Embed a question as a query."""
        kwargs = _with_input_type(self.model, kwargs, "query")
        return super().embed_documents([text], **kwargs)[0]

    async def aembed_documents(
        self, texts: list[str], chunk_size: int | None = None, **kwargs: Any
    ) -> list[list[float]]:
        """Embed document chunks as passages."""
        kwargs = _with_input_type(self.model, kwargs, "passage")
        return await super().aembed_documents(texts, chunk_size=chunk_size, **kwargs)

    async def aembed_query(self, text: str, **kwargs: Any) -> list[float]:
        """Embed a question as a query."""
        kwargs = _with_input_type(self.model, kwargs, "query")
        embeddings = await super().aembed_documents([text], **kwargs)
        return embeddings[0]


def build_embeddings() -> OpenAIEmbeddings:
    """Return the shared dense embedding client.

    Returns:
        OpenAI-compatible embeddings pointed at the detected embedder.
    """
    global _embeddings
    if _embeddings is None:
        kwargs: dict[str, Any] = {
            "model": settings.LONG_TERM_MEMORY_EMBEDDER_MODEL,
            "api_key": settings.EMBEDDER_API_KEY,
            "check_embedding_ctx_length": False,
        }
        if settings.EMBEDDER_BASE_URL:
            kwargs["base_url"] = settings.EMBEDDER_BASE_URL
        _embeddings = _InputTypedEmbeddings(**kwargs)
    return _embeddings


async def get_sparse_embeddings() -> FastEmbedSparse:
    """Return the shared local BM25 encoder, loading it on first use.

    Returns:
        FastEmbed sparse encoder for ``Qdrant/bm25``.
    """
    global _sparse
    if _sparse is None:
        _sparse = await asyncio.to_thread(FastEmbedSparse, model_name="Qdrant/bm25")
    return _sparse
