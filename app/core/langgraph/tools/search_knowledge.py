"""Search the user's uploaded documents."""

from typing import Annotated

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolArg, tool

from app.core.logging import logger
from app.core.prompts import knowledge_search_fallback
from app.rag.retrieve_graph import retrieve_document_context


@tool
async def search_knowledge(query: str, config: Annotated[RunnableConfig, InjectedToolArg]) -> str:
    """Search documents this user has uploaded.

    Use this when the answer may be in those files. Do not use it for the live
    web or for personal memory from earlier chats.

    Args:
        query: Short search string.
        config: Runtime config carrying the session user id. Hidden from the model.

    Returns:
        Parent sections from the user's uploads, or a sentence when nothing matched.
    """
    metadata = config.get("metadata") or {}
    user_id = metadata.get("user_id")
    if not user_id:
        logger.warning("knowledge_search_missing_user")
        return "Document search is unavailable because the user id is missing."
    logger.info("knowledge_search_started", user_id=str(user_id))
    context = await retrieve_document_context(query, str(user_id))
    logger.info("knowledge_search_completed", user_id=str(user_id), characters=len(context))
    return context


search_knowledge.description = knowledge_search_fallback()
search_knowledge.handle_tool_error = True
