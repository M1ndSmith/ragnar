"""LangGraph tools for enhanced language model capabilities.

This package contains custom tools that can be used with LangGraph to extend
the capabilities of language models. Currently includes document search and
human confirmation.
"""

from langchain_core.tools.base import BaseTool

from .ask_human import ask_human
from .search_knowledge import search_knowledge

tools: list[BaseTool] = [search_knowledge, ask_human]
