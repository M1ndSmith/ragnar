"""LLM model registry with pre-initialized instances."""

from typing import (
    Any,
    Dict,
    List,
    cast,
    override,
)

from langchain_core.language_models import LanguageModelInput
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from app.core.config import settings
from app.core.logging import logger


class _ProviderChatOpenAI(ChatOpenAI):
    """ChatOpenAI that keeps ``max_tokens`` for non-OpenAI compatible APIs.

    Installed ``ChatOpenAI`` rewrites ``max_tokens`` to ``max_completion_tokens``
    on every request. Groq, NVIDIA NIM, and Ollama expect ``max_tokens``.
    """

    @override
    def _get_request_payload(
        self,
        input_: LanguageModelInput,
        *,
        stop: list[str] | None = None,
        **kwargs: Any,
    ) -> dict:
        """Build the request body, restoring ``max_tokens`` for non-OpenAI providers."""
        payload = super()._get_request_payload(input_, stop=stop, **kwargs)
        if settings.LLM_PROVIDER != "openai" and "max_completion_tokens" in payload:
            payload["max_tokens"] = payload.pop("max_completion_tokens")
        return payload


def build_chat_model(model_name: str, **overrides: Any) -> ChatOpenAI:
    """Build a ChatOpenAI client for the detected provider.

    OpenAI models receive ``reasoning`` and ``max_completion_tokens``. Groq,
    NVIDIA NIM, and Ollama receive ``max_tokens`` and no reasoning payload.
    Every client uses the detected API key and base URL.

    Args:
        model_name: Provider model id.
        **overrides: Extra ChatOpenAI kwargs for a one-off call. ``reasoning``
            is dropped unless the detected provider is OpenAI.

    Returns:
        A ChatOpenAI instance pointed at the detected provider.
    """
    kwargs: Dict[str, Any] = {
        "model": model_name,
        "api_key": SecretStr(settings.LLM_API_KEY),
    }
    if settings.LLM_BASE_URL:
        kwargs["base_url"] = settings.LLM_BASE_URL

    if settings.LLM_PROVIDER == "openai":
        max_tokens = overrides.pop("max_tokens", None)
        overrides.pop("max_completion_tokens", None)
        kwargs["max_completion_tokens"] = settings.MAX_TOKENS if max_tokens is None else max_tokens
        if "reasoning" in overrides:
            kwargs["reasoning"] = overrides.pop("reasoning")
        elif model_name in settings.LLM_REASONING:
            kwargs["reasoning"] = {"effort": settings.LLM_REASONING[model_name]}
    else:
        overrides.pop("reasoning", None)
        overrides.pop("max_completion_tokens", None)
        if "max_tokens" not in overrides:
            kwargs["max_tokens"] = settings.MAX_TOKENS
        if "temperature" not in overrides:
            kwargs["temperature"] = settings.DEFAULT_LLM_TEMPERATURE

    kwargs.update(overrides)
    return _ProviderChatOpenAI(**kwargs)


class LLMRegistry:
    """Registry of available LLM models with pre-initialized instances.

    This class maintains a list of LLM configurations and provides
    methods to retrieve them by name with optional argument overrides.
    """

    # Ordered by preference: index 0 is the head of the circular fallback chain.
    # The list is built from whichever API key was detected at startup.
    LLMS: List[Dict[str, Any]] = [{"name": name, "llm": build_chat_model(name)} for name in settings.LLM_MODELS]

    @classmethod
    def get(cls, model_name: str, **kwargs) -> BaseChatModel:
        """Get an LLM by name with optional argument overrides.

        When kwargs are provided a fresh ChatOpenAI instance is returned with
        those overrides applied, leaving the shared registry entry untouched.
        The fresh instance keeps the detected provider's API key and base URL.

        Args:
            model_name: Name of the model to retrieve.
            **kwargs: Optional arguments to override default model configuration.

        Returns:
            BaseChatModel instance.

        Raises:
            ValueError: If model_name is not found in LLMS.
        """
        model_entry = next((entry for entry in cls.LLMS if entry["name"] == model_name), None)

        if not model_entry:
            available = ", ".join(entry["name"] for entry in cls.LLMS)
            raise ValueError(f"model '{model_name}' not found in registry. available models: {available}")

        if kwargs:
            base_llm = cast(ChatOpenAI, model_entry["llm"])
            logger.debug(
                "creating_llm_with_custom_args",
                model_name=model_name,
                model=base_llm.model_name,
                custom_args=list(kwargs.keys()),
            )
            return build_chat_model(base_llm.model_name, **kwargs)

        logger.debug("using_default_llm_instance", model_name=model_name)
        return model_entry["llm"]

    @classmethod
    def get_all_names(cls) -> List[str]:
        """Return all registered model names in order.

        Returns:
            List of model name strings.
        """
        return [entry["name"] for entry in cls.LLMS]

    @classmethod
    def get_model_at_index(cls, index: int) -> Dict[str, Any]:
        """Return the model entry at a specific index, wrapping to 0 if out of range.

        Args:
            index: Index into LLMS.

        Returns:
            Model entry dict.
        """
        if 0 <= index < len(cls.LLMS):
            return cls.LLMS[index]
        return cls.LLMS[0]


logger.info(
    "llm_provider_detected",
    provider=settings.LLM_PROVIDER,
    base_url=settings.LLM_BASE_URL or "https://api.openai.com/v1",
    default_model=settings.DEFAULT_LLM_MODEL,
    models=settings.LLM_MODELS,
    ignored_keys=settings.LLM_IGNORED_KEYS,
    ignored_default_model=settings.LLM_IGNORED_DEFAULT_MODEL,
    embedder_provider=settings.EMBEDDER_PROVIDER,
    embedder_model=settings.LONG_TERM_MEMORY_EMBEDDER_MODEL,
    embedder_base_url=settings.EMBEDDER_BASE_URL or "https://api.openai.com/v1",
    ignored_embedder_keys=settings.EMBEDDER_IGNORED_KEYS,
    ignored_embedder_model=settings.EMBEDDER_IGNORED_MODEL,
)
