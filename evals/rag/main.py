"""RAG evaluation dataset and runner.

Ingests a fixture into Qdrant, retrieves with the retrieval graph, answers with
the detected chat model, and scores the rows with RAGAS.
"""

import asyncio
import json
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from ragas import evaluate
from ragas.dataset_schema import EvaluationDataset
from ragas.metrics._answer_relevance import answer_relevancy
from ragas.metrics._context_precision import context_precision
from ragas.metrics._context_recall import context_recall
from ragas.metrics._faithfulness import faithfulness

from app.core.config import settings
from app.core.logging import logger
from app.rag.embeddings import build_embeddings
from app.rag.ingest_graph import ingest_document
from app.rag.retrieve_graph import get_retrieve_graph
from app.rag.store import get_document_store
from app.services.llm.registry import build_chat_model
from app.utils.graph import extract_text_content

_DIR = Path(__file__).resolve().parent
_GOLDEN = _DIR / "golden.json"
_EVAL_USER_ID = "rag-eval"
_ANSWER_INSTRUCTIONS = (
    "Answer the question using only the retrieved document sections. "
    "If they do not contain the answer, say you do not know."
)


def _model_kwargs() -> dict[str, float]:
    """Return generation kwargs the detected provider accepts.

    Returns:
        Temperature for Groq, NVIDIA, and Ollama. Empty for OpenAI reasoning models.
    """
    if settings.LLM_PROVIDER == "openai":
        return {}
    return {"temperature": 0}


async def _answer(question: str, context: str) -> str:
    """Ask the chat model to answer from retrieved sections.

    Args:
        question: User question from the golden set.
        context: Parent sections returned by retrieval.

    Returns:
        The model's answer text.
    """
    model = build_chat_model(settings.EVALUATION_LLM, **_model_kwargs())
    response = await model.ainvoke(
        [
            SystemMessage(content=_ANSWER_INSTRUCTIONS),
            HumanMessage(content=f"Question: {question}\n\nRetrieved sections:\n{context}"),
        ]
    )
    return extract_text_content(response.content)


async def collect_samples() -> list[dict[str, str | list[str]]]:
    """Ingest the fixture and run retrieval plus generation for each question.

    Returns:
        RAGAS single-turn rows.
    """
    golden = json.loads(_GOLDEN.read_text())
    store = await get_document_store()
    await store.delete_user(_EVAL_USER_ID)
    seen_sources: set[str] = set()
    for row in golden:
        source_name = Path(row["source"]).name
        if source_name in seen_sources:
            continue
        seen_sources.add(source_name)
        fixture = _DIR / "fixtures" / source_name
        chunks = await ingest_document(fixture.read_bytes(), fixture.name, _EVAL_USER_ID)
        logger.info("rag_eval_ingested", filename=fixture.name, chunks=chunks)

    samples: list[dict[str, str | list[str]]] = []
    graph = get_retrieve_graph()
    for row in golden:
        result = await graph.ainvoke(
            {
                "query": row["question"],
                "user_id": _EVAL_USER_ID,
                "dense_vector": [],
                "sparse_indices": [],
                "sparse_values": [],
                "hits": [],
                "sections": [],
                "context": "",
            }
        )
        sections = list(result.get("sections") or [])
        context = str(result["context"])
        answer = await _answer(row["question"], context)
        logger.info("rag_eval_answered", question=row["question"], sections=len(sections))
        samples.append(
            {
                "user_input": row["question"],
                "retrieved_contexts": sections or [context],
                "response": answer,
                "reference": row["reference"],
            }
        )
    return samples


def main() -> None:
    """Ingest, retrieve, answer, and print RAGAS scores."""
    print(f"Provider: {settings.LLM_PROVIDER}")
    print(f"Judge model: {settings.EVALUATION_LLM}")
    print(f"Qdrant: {settings.QDRANT_URL} collection {settings.QDRANT_COLLECTION}")
    samples = asyncio.run(collect_samples())
    for sample in samples:
        print(f"\nQ: {sample['user_input']}")
        print(f"A: {sample['response']}")
    dataset = EvaluationDataset.from_list(samples)
    result = evaluate(
        dataset,
        metrics=[context_precision, context_recall, faithfulness, answer_relevancy],
        llm=build_chat_model(settings.EVALUATION_LLM, **_model_kwargs()),
        embeddings=build_embeddings(),
        raise_exceptions=True,
        show_progress=True,
    )
    print("\nRAGAS scores")
    print(result)


if __name__ == "__main__":
    main()
