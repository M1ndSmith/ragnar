"""Turn retrieved child chunks into parent sections for the chat model."""

from langchain_core.documents import Document

_NO_MATCH = "No matching documents were found in the user's uploads."


def expand_parents(documents: list[Document]) -> list[str]:
    """Deduplicate child hits and return their parent sections.

    Args:
        documents: Hybrid-search hits, best match first.

    Returns:
        One block per parent, in first-hit order. Each block includes the
        source filename, header path, and full parent text.
    """
    seen: set[str] = set()
    sections: list[str] = []
    for document in documents:
        parent_id = str(document.metadata.get("parent_id") or document.page_content)
        if parent_id in seen:
            continue
        seen.add(parent_id)
        source = str(document.metadata.get("source") or "unknown")
        header_path = str(document.metadata.get("header_path") or "")
        text = str(document.metadata.get("parent_text") or document.page_content)
        lines = [f"Source: {source}"]
        if header_path:
            lines.append(f"Section: {header_path}")
        lines.extend(["", text])
        sections.append("\n".join(lines))
    return sections


def format_context(sections: list[str]) -> str:
    """Join parent sections into the string the chat model reads.

    Args:
        sections: Blocks from ``expand_parents``.

    Returns:
        The joined sections, or a sentence when nothing matched.
    """
    if not sections:
        return _NO_MATCH
    return "\n\n---\n\n".join(sections)
