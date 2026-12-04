"""Qdrant hybrid store for per-user document chunks.

One collection holds a dense vector named ``dense`` and a sparse vector named
``bm25``. Search and upserts always carry the session user's id.
"""

import asyncio

from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore, RetrievalMode
from qdrant_client import QdrantClient, models

from app.core.config import settings
from app.core.logging import logger
from app.rag.embeddings import build_embeddings, get_sparse_embeddings

DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "bm25"

_store: "DocumentStore | None" = None
_lock = asyncio.Lock()


def _qdrant_client() -> QdrantClient:
    """Build a Qdrant client from settings.

    Returns:
        In-memory client when ``QDRANT_URL`` is ``:memory:``, otherwise a URL client.
    """
    if settings.QDRANT_URL == ":memory:":
        return QdrantClient(location=":memory:")
    return QdrantClient(url=settings.QDRANT_URL)


def user_filter(user_id: str) -> models.Filter:
    """Build a payload filter for one user's chunks.

    Args:
        user_id: Session user id stored on each point.

    Returns:
        Qdrant filter matching ``metadata.user_id``.
    """
    return models.Filter(
        must=[
            models.FieldCondition(
                key="metadata.user_id",
                match=models.MatchValue(value=user_id),
            )
        ]
    )


def _dense_size(client: QdrantClient, collection_name: str) -> int | None:
    """Read the dense vector size of an existing collection.

    Args:
        client: Open Qdrant client.
        collection_name: Collection to inspect.

    Returns:
        Size of the ``dense`` vector, or None when the collection has no named dense vector.
    """
    info = client.get_collection(collection_name=collection_name)
    vectors = info.config.params.vectors
    if isinstance(vectors, dict):
        params = vectors.get(DENSE_VECTOR_NAME)
        if params is None:
            return None
        return int(params.size)
    if vectors is None:
        return None
    return int(vectors.size)


class DocumentStore:
    """Hybrid Qdrant collection of child chunks."""

    def __init__(self, client: QdrantClient | None = None):
        """Create a store. The collection is created on first use.

        Args:
            client: Optional client. Tests and evals can pass an in-memory client.
        """
        self._client = client or _qdrant_client()
        self._vectors: QdrantVectorStore | None = None

    @property
    def ready(self) -> bool:
        """Whether the collection client has been created."""
        return self._vectors is not None

    async def ensure(self) -> QdrantVectorStore:
        """Create the collection when missing and return the vector store.

        Returns:
            Hybrid vector store bound to this client.

        Raises:
            RuntimeError: When an existing collection's dense size does not match
                the configured embedding dimensions.
        """
        if self._vectors is not None:
            return self._vectors

        name = settings.QDRANT_COLLECTION
        exists = await asyncio.to_thread(self._client.collection_exists, name)
        if not exists:
            size = settings.EMBEDDING_DIMS
            if size is None:
                probe = await build_embeddings().aembed_query("dimension probe")
                size = len(probe)
            await asyncio.to_thread(self._create_collection, name, size)
            logger.info("qdrant_collection_created", collection=name, dimensions=size)
        elif settings.EMBEDDING_DIMS is not None:
            actual = await asyncio.to_thread(_dense_size, self._client, name)
            if actual != settings.EMBEDDING_DIMS:
                logger.error(
                    "qdrant_dimension_mismatch",
                    collection=name,
                    expected=settings.EMBEDDING_DIMS,
                    actual=actual,
                )
                raise RuntimeError(
                    f"Qdrant collection '{name}' has dense size {actual}, expected {settings.EMBEDDING_DIMS}"
                )
            logger.info("qdrant_collection_ready", collection=name)
        else:
            logger.info("qdrant_collection_ready", collection=name)

        if settings.QDRANT_URL != ":memory:":
            await asyncio.to_thread(self._ensure_user_index, name)
        sparse = await get_sparse_embeddings()
        self._vectors = QdrantVectorStore(
            client=self._client,
            collection_name=name,
            embedding=build_embeddings(),
            sparse_embedding=sparse,
            retrieval_mode=RetrievalMode.HYBRID,
            vector_name=DENSE_VECTOR_NAME,
            sparse_vector_name=SPARSE_VECTOR_NAME,
            validate_collection_config=False,
        )
        return self._vectors

    def _create_collection(self, name: str, size: int) -> None:
        """Create the hybrid collection.

        Args:
            name: Collection name.
            size: Dense vector length.
        """
        self._client.create_collection(
            collection_name=name,
            vectors_config={DENSE_VECTOR_NAME: models.VectorParams(size=size, distance=models.Distance.COSINE)},
            sparse_vectors_config={
                SPARSE_VECTOR_NAME: models.SparseVectorParams(modifier=models.Modifier.IDF),
            },
        )

    def _ensure_user_index(self, name: str) -> None:
        """Index ``metadata.user_id`` so filtered search does not scan the payload.

        Args:
            name: Collection name.
        """
        try:
            self._client.create_payload_index(
                collection_name=name,
                field_name="metadata.user_id",
                field_schema=models.PayloadSchemaType.KEYWORD,
            )
        except Exception as exc:
            logger.debug("qdrant_payload_index_unchanged", error=str(exc))

    async def add(self, documents: list[Document]) -> int:
        """Embed and upsert child chunks.

        Args:
            documents: Child documents. Each metadata dict must include ``user_id``.

        Returns:
            Number of points written.
        """
        if not documents:
            return 0
        store = await self.ensure()
        ids = await store.aadd_documents(documents)
        return len(ids)

    async def delete_user(self, user_id: str) -> None:
        """Delete every point owned by one user.

        Args:
            user_id: Session user id.
        """
        await self.ensure()
        await asyncio.to_thread(self._delete_user_sync, user_id)

    def _delete_user_sync(self, user_id: str) -> None:
        """Delete one user's points on the calling thread.

        Args:
            user_id: Session user id.
        """
        self._client.delete(
            collection_name=settings.QDRANT_COLLECTION,
            points_selector=models.FilterSelector(filter=user_filter(user_id)),
        )

    async def search(
        self,
        *,
        dense: list[float],
        sparse_indices: list[int],
        sparse_values: list[float],
        user_id: str,
        k: int,
    ) -> list[Document]:
        """Fuse dense and BM25 search with reciprocal rank fusion.

        Args:
            dense: Query dense vector.
            sparse_indices: BM25 token indices.
            sparse_values: BM25 token weights.
            user_id: Restrict hits to this user.
            k: Maximum child hits.

        Returns:
            Matching child documents, best first.
        """
        store = await self.ensure()
        return await asyncio.to_thread(
            self._search_sync,
            store,
            dense,
            sparse_indices,
            sparse_values,
            user_id,
            k,
        )

    def _search_sync(
        self,
        store: QdrantVectorStore,
        dense: list[float],
        sparse_indices: list[int],
        sparse_values: list[float],
        user_id: str,
        k: int,
    ) -> list[Document]:
        """Run hybrid query_points on the calling thread.

        Args:
            store: Ready vector store.
            dense: Query dense vector.
            sparse_indices: BM25 token indices.
            sparse_values: BM25 token weights.
            user_id: Payload filter value.
            k: Maximum child hits.

        Returns:
            Matching child documents.
        """
        query_filter = user_filter(user_id)
        points = self._client.query_points(
            collection_name=store.collection_name,
            prefetch=[
                models.Prefetch(using=DENSE_VECTOR_NAME, query=dense, filter=query_filter, limit=k),
                models.Prefetch(
                    using=SPARSE_VECTOR_NAME,
                    query=models.SparseVector(indices=sparse_indices, values=sparse_values),
                    filter=query_filter,
                    limit=k,
                ),
            ],
            query=models.FusionQuery(fusion=models.Fusion.RRF),
            query_filter=query_filter,
            limit=k,
            with_payload=True,
        ).points
        return [
            QdrantVectorStore._document_from_point(
                point,
                store.collection_name,
                store.content_payload_key,
                store.metadata_payload_key,
            )
            for point in points
        ]


async def get_document_store() -> DocumentStore:
    """Return the process-wide document store, creating the collection once.

    Returns:
        Shared ``DocumentStore``.
    """
    global _store
    if _store is not None and _store.ready:
        return _store
    async with _lock:
        if _store is None:
            _store = DocumentStore()
        await _store.ensure()
        return _store


def reset_document_store(store: DocumentStore | None = None) -> None:
    """Replace the shared store. Used by tests and the in-memory eval path.

    Args:
        store: Store to install. ``None`` clears the singleton.
    """
    global _store
    _store = store
