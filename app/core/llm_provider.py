"""Detect which OpenAI-compatible LLM provider to use from environment keys."""

from dataclasses import dataclass


GROQ_BASE_URL = "https://api.groq.com/openai/v1"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
DEFAULT_OLLAMA_HOST = "http://localhost:11434"
OLLAMA_API_KEY = "ollama"

# Placeholder strings shipped in examples. A copied template must not count as a real key.
_PLACEHOLDER_KEYS = {
    "your-llm-api-key",
    "your-openai-api-key",
    "your-groq-api-key",
    "your-nvidia-api-key",
    "your-atlascloud-key",
    "<your-atlascloud-key>",
    "changeme",
    "change_me",
}

# (model name, reasoning effort). Effort is sent only for the OpenAI provider.
OPENAI_MODELS: list[tuple[str, str]] = [
    ("gpt-5.6-luna", "medium"),
    ("gpt-5.4", "medium"),
    ("gpt-5.4-mini", "low"),
    ("gpt-5.4-nano", "low"),
]
GROQ_MODELS = ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]
NVIDIA_MODELS = ["meta/llama-3.3-70b-instruct", "meta/llama-3.1-8b-instruct"]
OLLAMA_MODELS = ["llama3.2"]

# Names that mean "this belongs to OpenAI" even when they are not in the fallback list.
_OPENAI_EXTRA_MODELS = {"gpt-5", "gpt-5-mini", "gpt-5-nano"}

_EMBEDDING_DIMS = {
    "text-embedding-3-small": 1536,
    "text-embedding-3-large": 3072,
    "nvidia/nv-embedqa-e5-v5": 1024,
    "nomic-embed-text": 768,
}

_PROVIDER_EMBEDDERS = {
    "openai": "text-embedding-3-small",
    "nvidia": "nvidia/nv-embedqa-e5-v5",
    "ollama": "nomic-embed-text",
}

_EMBEDDER_CATALOGS = {
    "openai": {"text-embedding-3-small", "text-embedding-3-large"},
    "nvidia": {"nvidia/nv-embedqa-e5-v5"},
    "ollama": {"nomic-embed-text"},
}


@dataclass(frozen=True)
class DetectedLLM:
    """Resolved chat provider and the separately detected embedder."""

    provider: str
    api_key: str
    base_url: str | None
    models: list[str]
    reasoning: dict[str, str]
    default_model: str
    ignored_keys: list[str]
    ignored_default_model: str | None
    memory_model: str
    embedder_provider: str
    embedder_model: str
    embedder_api_key: str
    embedder_base_url: str | None
    embedding_dims: int | None
    ignored_embedder_keys: list[str]
    ignored_embedder_model: str | None


def _present(value: str) -> str:
    """Return a stripped key, or an empty string when it is missing or a placeholder."""
    cleaned = value.strip()
    if not cleaned or cleaned.lower() in _PLACEHOLDER_KEYS:
        return ""
    return cleaned


def _openai_v1(host: str) -> str:
    """Append ``/v1`` when the host does not already end with it."""
    cleaned = host.rstrip("/")
    if cleaned.endswith("/v1"):
        return cleaned
    return f"{cleaned}/v1"


def _catalogs() -> dict[str, set[str]]:
    """Return known chat-model names for each provider, used to spot a foreign default."""
    return {
        "openai": {name for name, _ in OPENAI_MODELS} | _OPENAI_EXTRA_MODELS,
        "groq": set(GROQ_MODELS),
        "nvidia": set(NVIDIA_MODELS),
        "ollama": set(OLLAMA_MODELS),
    }


def _is_foreign(model: str, provider: str) -> bool:
    """Return True when ``model`` is a known model of a different provider."""
    for name, models in _catalogs().items():
        if name != provider and model in models:
            return True
    return False


def _resolve_models(
    provider: str,
    ollama_models: str | None,
    requested_default: str | None,
) -> tuple[list[str], str, dict[str, str], str | None]:
    """Pick the fallback list and the starting model for the detected provider.

    Args:
        provider: Detected provider name.
        ollama_models: Raw ``OLLAMA_MODELS`` value, or None when unset.
        requested_default: Raw ``DEFAULT_LLM_MODEL`` value, or None when unset.

    Returns:
        Model names in fallback order, the starting model, per-model reasoning
        effort (OpenAI only), and a requested model that was ignored because it
        belongs to another provider.
    """
    reasoning: dict[str, str] = {}
    ollama_list_replaced = False
    if provider == "openai":
        names = [name for name, _effort in OPENAI_MODELS]
        reasoning = {name: effort for name, effort in OPENAI_MODELS}
    elif provider == "groq":
        names = list(GROQ_MODELS)
    elif provider == "nvidia":
        names = list(NVIDIA_MODELS)
    else:
        if ollama_models is not None and ollama_models.strip():
            parsed = [item.strip() for item in ollama_models.split(",") if item.strip()]
            names = parsed or list(OLLAMA_MODELS)
            ollama_list_replaced = True
        else:
            names = list(OLLAMA_MODELS)

    requested = requested_default.strip() if requested_default else ""
    ignored_default: str | None = None
    if requested and requested in names:
        default = requested
    elif requested and not _is_foreign(requested, provider) and not ollama_list_replaced:
        names = [requested] + [name for name in names if name != requested]
        default = requested
        if provider == "openai":
            reasoning[requested] = "medium"
    else:
        if requested and _is_foreign(requested, provider):
            ignored_default = requested
        default = names[0]
    return names, default, reasoning, ignored_default


def _resolve_memory_model(provider: str, names: list[str], requested: str | None) -> str:
    """Use an explicit memory model unless it belongs to another provider."""
    if requested and requested.strip() and not _is_foreign(requested.strip(), provider):
        return requested.strip()
    return names[-1]


def detect_llm(
    *,
    groq_api_key: str = "",
    nvidia_api_key: str = "",
    openai_api_key: str = "",
    ollama_base_url: str | None = None,
    ollama_models: str | None = None,
    default_llm_model: str | None = None,
    long_term_memory_model: str | None = None,
    long_term_memory_embedder_model: str | None = None,
) -> DetectedLLM:
    """Select a provider from the first non-empty API key.

    Order is Groq, then NVIDIA NIM, then OpenAI. When none of those keys are
    set, the provider is local Ollama.

    Args:
        groq_api_key: ``GROQ_API_KEY`` value.
        nvidia_api_key: ``NVIDIA_API_KEY`` value.
        openai_api_key: ``OPENAI_API_KEY`` value.
        ollama_base_url: ``OLLAMA_BASE_URL`` when the variable is set, otherwise None.
        ollama_models: ``OLLAMA_MODELS`` when set, otherwise None.
        default_llm_model: ``DEFAULT_LLM_MODEL`` when set, otherwise None.
        long_term_memory_model: ``LONG_TERM_MEMORY_MODEL`` when set, otherwise None.
        long_term_memory_embedder_model: ``LONG_TERM_MEMORY_EMBEDDER_MODEL`` when set, otherwise None.

    Returns:
        The detected chat provider and a separately detected embedder.

    Raises:
        RuntimeError: When no cloud key is set and ``OLLAMA_BASE_URL`` is empty, or
            when no embedding key is set and ``OLLAMA_BASE_URL`` is empty.
    """
    keys = {
        "GROQ_API_KEY": _present(groq_api_key),
        "NVIDIA_API_KEY": _present(nvidia_api_key),
        "OPENAI_API_KEY": _present(openai_api_key),
    }
    ollama_host = DEFAULT_OLLAMA_HOST if ollama_base_url is None else ollama_base_url.strip()
    ollama_available = bool(ollama_host)

    if keys["GROQ_API_KEY"]:
        provider = "groq"
        api_key = keys["GROQ_API_KEY"]
        base_url = GROQ_BASE_URL
    elif keys["NVIDIA_API_KEY"]:
        provider = "nvidia"
        api_key = keys["NVIDIA_API_KEY"]
        base_url = NVIDIA_BASE_URL
    elif keys["OPENAI_API_KEY"]:
        provider = "openai"
        api_key = keys["OPENAI_API_KEY"]
        base_url = None
    else:
        if not ollama_available:
            raise RuntimeError(
                "No cloud API key is set and OLLAMA_BASE_URL is empty. "
                "Set GROQ_API_KEY, NVIDIA_API_KEY, OPENAI_API_KEY, or OLLAMA_BASE_URL."
            )
        provider = "ollama"
        api_key = OLLAMA_API_KEY
        base_url = _openai_v1(ollama_host)

    selected_env = {
        "groq": "GROQ_API_KEY",
        "nvidia": "NVIDIA_API_KEY",
        "openai": "OPENAI_API_KEY",
        "ollama": "",
    }[provider]
    ignored = [name for name, value in keys.items() if value and name != selected_env]

    names, default_model, reasoning, ignored_default = _resolve_models(provider, ollama_models, default_llm_model)
    memory_model = _resolve_memory_model(provider, names, long_term_memory_model)
    (
        embedder_provider,
        embedder_model,
        embedder_api_key,
        embedder_base_url,
        ignored_embedder_keys,
        ignored_embedder_model,
    ) = _resolve_embedder(
        openai_api_key=keys["OPENAI_API_KEY"],
        nvidia_api_key=keys["NVIDIA_API_KEY"],
        ollama_host=ollama_host,
        ollama_available=ollama_available,
        requested_model=long_term_memory_embedder_model,
    )
    return DetectedLLM(
        provider=provider,
        api_key=api_key,
        base_url=base_url,
        models=names,
        reasoning=reasoning,
        default_model=default_model,
        ignored_keys=ignored,
        ignored_default_model=ignored_default,
        memory_model=memory_model,
        embedder_provider=embedder_provider,
        embedder_model=embedder_model,
        embedder_api_key=embedder_api_key,
        embedder_base_url=embedder_base_url,
        embedding_dims=_EMBEDDING_DIMS.get(embedder_model),
        ignored_embedder_keys=ignored_embedder_keys,
        ignored_embedder_model=ignored_embedder_model,
    )


def _embedder_is_foreign(model: str, provider: str) -> bool:
    """Return True when ``model`` is a known embedding model of a different provider."""
    for name, models in _EMBEDDER_CATALOGS.items():
        if name != provider and model in models:
            return True
    return False


def _resolve_embedder(
    *,
    openai_api_key: str,
    nvidia_api_key: str,
    ollama_host: str,
    ollama_available: bool,
    requested_model: str | None,
) -> tuple[str, str, str, str | None, list[str], str | None]:
    """Choose an embedding provider from API keys, independent of chat.

    Groq has no embeddings API and is not considered. The first remaining key
    wins: NVIDIA, then OpenAI, otherwise local Ollama.

    Args:
        openai_api_key: Present ``OPENAI_API_KEY``, or an empty string.
        nvidia_api_key: Present ``NVIDIA_API_KEY``, or an empty string.
        ollama_host: Ollama host, possibly empty when the variable was set blank.
        ollama_available: Whether ``ollama_host`` is non-empty.
        requested_model: ``LONG_TERM_MEMORY_EMBEDDER_MODEL`` when set, otherwise None.

    Returns:
        Provider name, model id, API key, base URL, ignored embedding key names,
        and a requested model that was ignored because it belongs to another provider.

    Raises:
        RuntimeError: When no embedding key is set and ``OLLAMA_BASE_URL`` is empty.
    """
    keys = {
        "NVIDIA_API_KEY": nvidia_api_key,
        "OPENAI_API_KEY": openai_api_key,
    }
    if keys["NVIDIA_API_KEY"]:
        provider = "nvidia"
        api_key = keys["NVIDIA_API_KEY"]
        base_url: str | None = NVIDIA_BASE_URL
    elif keys["OPENAI_API_KEY"]:
        provider = "openai"
        api_key = keys["OPENAI_API_KEY"]
        base_url = None
    else:
        if not ollama_available:
            raise RuntimeError(
                "No embedding API key is set and OLLAMA_BASE_URL is empty. "
                "Set NVIDIA_API_KEY, OPENAI_API_KEY, or OLLAMA_BASE_URL."
            )
        provider = "ollama"
        api_key = OLLAMA_API_KEY
        base_url = _openai_v1(ollama_host)

    selected_env = {"nvidia": "NVIDIA_API_KEY", "openai": "OPENAI_API_KEY", "ollama": ""}[provider]
    ignored = [name for name, value in keys.items() if value and name != selected_env]

    explicit = requested_model.strip() if requested_model else ""
    ignored_model: str | None = None
    if explicit and _embedder_is_foreign(explicit, provider):
        ignored_model = explicit
        model = _PROVIDER_EMBEDDERS[provider]
    else:
        model = explicit or _PROVIDER_EMBEDDERS[provider]
    return provider, model, api_key, base_url, ignored, ignored_model
