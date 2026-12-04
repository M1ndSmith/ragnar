"""This file contains the prompts for the agent."""

import os
from datetime import datetime
from typing import Optional

from app.core.config import settings
from app.core.logging import logger

_PROMPTS_DIR = os.path.dirname(__file__)

# Read templates once at module load — no file I/O per request.
# Langfuse prompts, when tracing is enabled, override these at call time.
with open(os.path.join(_PROMPTS_DIR, "system.md"), "r") as _f:
    _SYSTEM_PROMPT_TEMPLATE = _f.read()

with open(os.path.join(_PROMPTS_DIR, "session_title.md"), "r") as _f:
    SESSION_TITLE_PROMPT = _f.read()

with open(os.path.join(_PROMPTS_DIR, "knowledge_search.md"), "r") as _f:
    _KNOWLEDGE_SEARCH_PROMPT = _f.read().strip()


def knowledge_search_fallback() -> str:
    """Return the on-disk description for the document-search tool.

    Returns:
        Tool description used when Langfuse is disabled or unreachable.
    """
    return _KNOWLEDGE_SEARCH_PROMPT


def _render_prompt(name: str, fallback: str, variables: dict[str, str] | None = None) -> str:
    """Load a Langfuse text prompt, or format the local file.

    Local templates use Python ``str.format`` placeholders. Langfuse prompts
    use ``{{variable}}``. A fallback client is rendered from the file so a
    missing remote prompt does not leave single-brace placeholders in place.

    Args:
        name: Langfuse prompt name. The label is ``production``.
        fallback: File text used when Langfuse is off, missing, or failing.
        variables: Values for the template. ``None`` means the text has no variables.

    Returns:
        The prompt text ready to send.
    """
    local = fallback if variables is None else fallback.format(**variables)
    if not settings.LANGFUSE_TRACING_ENABLED:
        return local
    try:
        from langfuse import get_client

        prompt = get_client().get_prompt(
            name,
            label="production",
            type="text",
            fallback=fallback,
            max_retries=1,
            fetch_timeout_seconds=2,
        )
    except Exception as exc:
        logger.warning("langfuse_prompt_unavailable", prompt_name=name, error=str(exc))
        return local
    if prompt.is_fallback:
        return local
    compiled = prompt.compile(**(variables or {}))
    if not isinstance(compiled, str) or not compiled.strip():
        return local
    return compiled


def load_system_prompt(username: Optional[str] = None, long_term_memory: str = "", **kwargs: str) -> str:
    """Load the system prompt from Langfuse, or from the local file.

    Args:
        username: Display name of the current user.
        long_term_memory: Memory text already retrieved for this turn.
        **kwargs: Extra template variables.

    Returns:
        The compiled system prompt.
    """
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    user_context = f"# User\nYou are talking to {username}.\n" if username else ""
    variables = {
        "agent_name": settings.PROJECT_NAME + " Agent",
        "current_date_and_time": now,
        "time": now,
        "user_context": user_context,
        "username": username or "",
        "long_term_memory": long_term_memory,
    }
    variables.update(kwargs)
    return _render_prompt("system", _SYSTEM_PROMPT_TEMPLATE, variables)


def load_knowledge_search_prompt() -> str:
    """Load the document-search tool description from Langfuse, or from the file.

    Returns:
        Tool description text.
    """
    return _render_prompt("knowledge_search", _KNOWLEDGE_SEARCH_PROMPT)


def refresh_knowledge_search_tool() -> None:
    """Apply the managed knowledge-search prompt to the chat tool.

    The caller rebinds tools afterward. ``bind_tools`` snapshots the description.
    """
    from app.core.langgraph.tools.search_knowledge import search_knowledge

    search_knowledge.description = load_knowledge_search_prompt()
    logger.info("knowledge_search_prompt_refreshed")
