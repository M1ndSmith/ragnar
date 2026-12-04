"""Application configuration management.

Behavior settings load from ``config.yaml``. Secrets and machine addresses stay in
the environment. A set environment variable replaces the YAML value of the same name.
"""

import os
from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from app.core.llm_provider import detect_llm


WEAK_JWT_SECRET_KEYS = {
    "",
    "changeme",
    "change_me",
    "change_me_to_a_random_32_plus_char_string",
    "supersecretkeythatshouldbechangedforproduction",
    "your-jwt-secret-key",
}


# Define environment types
class Environment(str, Enum):
    """Application environment types.

    Defines the possible environments the application can run in:
    development, staging, production, and test.
    """

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


# Determine environment
def get_environment() -> Environment:
    """Get the current environment.

    Returns:
        Environment: The current environment (development, staging, production, or test)
    """
    match os.getenv("APP_ENV", "development").lower():
        case "production" | "prod":
            return Environment.PRODUCTION
        case "staging" | "stage":
            return Environment.STAGING
        case "test":
            return Environment.TEST
        case _:
            return Environment.DEVELOPMENT


# Load appropriate .env file based on environment
def load_env_file():
    """Load environment-specific .env file."""
    env = get_environment()
    print(f"Loading environment: {env}")
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))

    # Define env files in priority order
    env_files = [
        os.path.join(base_dir, f".env.{env.value}.local"),
        os.path.join(base_dir, f".env.{env.value}"),
        os.path.join(base_dir, ".env.local"),
        os.path.join(base_dir, ".env"),
    ]

    # Load the first env file that exists
    for env_file in env_files:
        if os.path.isfile(env_file):
            load_dotenv(dotenv_path=env_file)
            print(f"Loaded environment from {env_file}")
            return env_file

    # Fall back to default if no env file found
    return None


ENV_FILE = load_env_file()


# Parse list values from environment variables
def parse_list_from_env(env_key, default=None):
    """Parse a comma-separated list from an environment variable."""
    value = os.getenv(env_key)
    if not value:
        return default or []

    # Remove quotes if they exist
    value = value.strip("\"'")
    # Handle single value case
    if "," not in value:
        return [value]
    # Split comma-separated values
    return [item.strip() for item in value.split(",") if item.strip()]


def _config_path() -> Path:
    """Return the checked-in config file next to the application package."""
    return Path(__file__).resolve().parents[2] / "config.yaml"


def load_app_config() -> dict[str, Any]:
    """Load ``config.yaml``.

    Returns:
        The parsed document. It has a ``defaults`` map and one map per environment.

    Raises:
        RuntimeError: When the file is missing or is not a mapping.
    """
    path = _config_path()
    if not path.is_file():
        raise RuntimeError(f"Missing config file: {path}")
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(loaded, dict):
        raise RuntimeError(f"Config file must be a mapping: {path}")
    return loaded


def _lookup(config: dict[str, Any], environment: Environment, key: str) -> Any:
    """Resolve one setting.

    A non-empty environment variable wins. Otherwise the active environment
    section wins, then ``defaults``.

    Args:
        config: Parsed ``config.yaml``.
        environment: The active ``APP_ENV``.
        key: YAML key. The environment name is that key in upper case.

    Returns:
        The raw environment string, the YAML value, or None when nothing defines it.
    """
    env_key = key.upper()
    if env_key in os.environ and os.environ[env_key].strip():
        return os.environ[env_key]
    profile = config.get(environment.value) or {}
    if isinstance(profile, dict) and key in profile and profile[key] is not None:
        return profile[key]
    defaults = config.get("defaults") or {}
    if isinstance(defaults, dict) and key in defaults and defaults[key] is not None:
        return defaults[key]
    return None


def _require(config: dict[str, Any], environment: Environment, key: str) -> Any:
    """Return a configured value or raise when the key is missing."""
    value = _lookup(config, environment, key)
    if value is None:
        raise RuntimeError(f"config.yaml is missing '{key}'")
    return value


def _as_bool(value: Any) -> bool:
    """Coerce a YAML bool or an environment string to bool."""
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in ("true", "1", "t", "yes")


def _as_int(value: Any) -> int:
    """Coerce a YAML number or an environment string to int."""
    return int(value)


def _as_float(value: Any) -> float:
    """Coerce a YAML number or an environment string to float."""
    return float(value)


def _as_optional_str(value: Any) -> str | None:
    """Return a stripped string, or None when the value is empty."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _as_str_list(value: Any) -> list[str]:
    """Coerce a YAML list or a comma-separated environment string to a list."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    text = str(value).strip().strip("\"'")
    if not text:
        return []
    if "," not in text:
        return [text]
    return [item.strip() for item in text.split(",") if item.strip()]


def _rate_limits(config: dict[str, Any], environment: Environment) -> dict[str, list[str]]:
    """Build per-route rate limits.

    ``RATE_LIMIT_<ROUTE>`` replaces that route's YAML list when the variable is non-empty.

    Args:
        config: Parsed ``config.yaml``.
        environment: The active ``APP_ENV``.

    Returns:
        Route name to limit strings.
    """
    raw = _require(config, environment, "rate_limits")
    if not isinstance(raw, dict):
        raise RuntimeError("config.yaml rate_limits must be a mapping")
    limits: dict[str, list[str]] = {}
    for name, value in raw.items():
        env_key = f"RATE_LIMIT_{str(name).upper()}"
        if env_key in os.environ and os.environ[env_key].strip():
            limits[str(name)] = _as_str_list(os.environ[env_key])
        else:
            limits[str(name)] = _as_str_list(value)
    return limits


# Parse dict of lists from environment variables with prefix
def parse_dict_of_lists_from_env(prefix, default_dict=None):
    """Parse dictionary of lists from environment variables with a common prefix."""
    result = default_dict or {}

    # Look for all env vars with the given prefix
    for key, value in os.environ.items():
        if key.startswith(prefix):
            endpoint = key[len(prefix) :].lower()  # Extract endpoint name
            # Parse the values for this endpoint
            if value:
                value = value.strip("\"'")
                if "," in value:
                    result[endpoint] = [item.strip() for item in value.split(",") if item.strip()]
                else:
                    result[endpoint] = [value]

    return result


class Settings:
    """Application settings without using pydantic."""

    def __init__(self):
        """Initialize settings from ``config.yaml`` and the environment.

        A set environment variable replaces the YAML value. Secrets and service
        addresses are read only from the environment.
        """
        self.ENVIRONMENT = get_environment()
        config = load_app_config()

        def pick(key: str) -> Any:
            return _require(config, self.ENVIRONMENT, key)

        def pick_optional(key: str) -> str | None:
            return _as_optional_str(_lookup(config, self.ENVIRONMENT, key))

        # Application Settings
        self.PROJECT_NAME = str(pick("project_name"))
        self.VERSION = str(pick("version"))
        self.DESCRIPTION = str(pick("description"))
        self.API_V1_STR = str(pick("api_v1_str"))
        self.DEBUG = _as_bool(pick("debug"))

        # CORS Settings
        self.ALLOWED_ORIGINS = parse_list_from_env("ALLOWED_ORIGINS", ["*"])

        # Langfuse Configuration
        self.LANGFUSE_TRACING_ENABLED = _as_bool(pick("langfuse_tracing_enabled"))
        self.LANGFUSE_PUBLIC_KEY = os.getenv("LANGFUSE_PUBLIC_KEY", "")
        self.LANGFUSE_SECRET_KEY = os.getenv("LANGFUSE_SECRET_KEY", "")
        self.LANGFUSE_HOST = str(pick("langfuse_host"))

        # LangGraph Configuration
        # The first non-empty key wins: Groq, NVIDIA NIM, OpenAI. No cloud key means Ollama.
        self.OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
        self.NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
        detected = detect_llm(
            groq_api_key=self.GROQ_API_KEY,
            nvidia_api_key=self.NVIDIA_API_KEY,
            openai_api_key=self.OPENAI_API_KEY,
            ollama_base_url=os.environ["OLLAMA_BASE_URL"] if "OLLAMA_BASE_URL" in os.environ else None,
            ollama_models=pick_optional("ollama_models"),
            default_llm_model=pick_optional("default_llm_model"),
            long_term_memory_model=pick_optional("long_term_memory_model"),
            long_term_memory_embedder_model=pick_optional("long_term_memory_embedder_model"),
        )
        self.LLM_PROVIDER = detected.provider
        self.LLM_API_KEY = detected.api_key
        self.LLM_BASE_URL = detected.base_url
        self.LLM_MODELS = detected.models
        self.LLM_REASONING = detected.reasoning
        self.LLM_IGNORED_KEYS = detected.ignored_keys
        self.LLM_IGNORED_DEFAULT_MODEL = detected.ignored_default_model
        self.DEFAULT_LLM_MODEL = detected.default_model
        self.SESSION_NAMING_ENABLED = _as_bool(pick("session_naming_enabled"))
        self.DEFAULT_LLM_TEMPERATURE = _as_float(pick("default_llm_temperature"))
        self.MAX_TOKENS = _as_int(pick("max_tokens"))
        self.MAX_LLM_CALL_RETRIES = _as_int(pick("max_llm_call_retries"))
        self.LLM_TOTAL_TIMEOUT = _as_int(pick("llm_total_timeout"))

        # Long term memory Configuration
        self.LONG_TERM_MEMORY_MODEL = detected.memory_model
        self.EMBEDDER_PROVIDER = detected.embedder_provider
        self.LONG_TERM_MEMORY_EMBEDDER_MODEL = detected.embedder_model
        self.EMBEDDER_API_KEY = detected.embedder_api_key
        self.EMBEDDER_BASE_URL = detected.embedder_base_url
        self.EMBEDDING_DIMS = detected.embedding_dims
        self.EMBEDDER_IGNORED_KEYS = detected.ignored_embedder_keys
        self.EMBEDDER_IGNORED_MODEL = detected.ignored_embedder_model
        self.LONG_TERM_MEMORY_COLLECTION_NAME = str(pick("long_term_memory_collection_name"))
        # JWT Configuration
        self.JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "")
        self.JWT_ALGORITHM = str(pick("jwt_algorithm"))
        self.JWT_ACCESS_TOKEN_EXPIRE_DAYS = _as_int(pick("jwt_access_token_expire_days"))
        self.validate_jwt_secret_key()

        # Logging Configuration
        self.LOG_DIR = Path(str(pick("log_dir")))
        self.LOG_LEVEL = str(pick("log_level"))
        self.LOG_FORMAT = str(pick("log_format"))

        # Profiling Configuration (DEBUG only)
        self.PROFILING_DIR = Path(str(pick("profiling_dir")))
        self.PROFILING_THRESHOLD_SECONDS = _as_float(pick("profiling_threshold_seconds"))

        # Postgres Configuration
        self.POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
        self.POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
        self.POSTGRES_DB = os.getenv("POSTGRES_DB", "food_order_db")
        self.POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
        self.POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
        self.POSTGRES_POOL_SIZE = _as_int(pick("postgres_pool_size"))
        self.POSTGRES_MAX_OVERFLOW = _as_int(pick("postgres_max_overflow"))
        self.CHECKPOINT_TABLES = ["checkpoint_blobs", "checkpoint_writes", "checkpoints"]

        # Valkey/Redis Cache Configuration (optional — if host is set, caching is enabled)
        self.VALKEY_HOST = os.getenv("VALKEY_HOST", "")
        self.VALKEY_PORT = int(os.getenv("VALKEY_PORT", "6379"))
        self.VALKEY_DB = _as_int(pick("valkey_db"))
        self.VALKEY_PASSWORD = os.getenv("VALKEY_PASSWORD", "")
        self.VALKEY_MAX_CONNECTIONS = _as_int(pick("valkey_max_connections"))
        self.CACHE_TTL_SECONDS = _as_int(pick("cache_ttl_seconds"))

        # Document corpus (Qdrant). Separate from mem0 conversation memory.
        self.QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
        self.QDRANT_COLLECTION = str(pick("qdrant_collection"))
        self.RAG_CHILD_CHUNK_SIZE = _as_int(pick("rag_child_chunk_size"))
        self.RAG_CHILD_CHUNK_OVERLAP = _as_int(pick("rag_child_chunk_overlap"))
        self.RAG_TOP_K = _as_int(pick("rag_top_k"))
        self.RAG_MAX_UPLOAD_BYTES = _as_int(pick("rag_max_upload_bytes"))

        # Rate Limiting Configuration
        self.RATE_LIMIT_DEFAULT = _as_str_list(pick("rate_limit_default"))
        self.RATE_LIMIT_ENDPOINTS = _rate_limits(config, self.ENVIRONMENT)

        # Evaluation Configuration. Unset values follow the detected chat provider.
        self.EVALUATION_LLM = pick_optional("evaluation_llm") or self.LLM_MODELS[-1]
        self.EVALUATION_BASE_URL = os.getenv("EVALUATION_BASE_URL") or self.LLM_BASE_URL or "https://api.openai.com/v1"
        self.EVALUATION_API_KEY = os.getenv("EVALUATION_API_KEY") or self.LLM_API_KEY
        self.EVALUATION_SLEEP_TIME = _as_int(pick("evaluation_sleep_time"))

    def validate_jwt_secret_key(self):
        """Reject empty, short, or placeholder JWT secrets outside test runs."""
        if self.ENVIRONMENT == Environment.TEST:
            return

        secret = self.JWT_SECRET_KEY.strip()
        if len(secret) < 32:
            raise RuntimeError("JWT_SECRET_KEY must be at least 32 characters long")

        if secret.lower() in WEAK_JWT_SECRET_KEYS:
            raise RuntimeError("JWT_SECRET_KEY must be a strong random value, not a placeholder or default")


# Create settings instance
settings = Settings()
