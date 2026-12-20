from functools import lru_cache
from pydantic_settings import BaseSettings,SettingsConfigDict

# API key prefix -> (base URL, default model)
PROVIDER_DEFAULTS = {
    "gsk_": ("https://api.groq.com/openai/v1", "openai/gpt-oss-20b"),
    "xai-": ("https://api.x.ai/v1", "grok-4.20-0309-non-reasoning"),
}

# Extra request params for reasoning models, keyed by (base URL, model-name prefix).
# Without them these models can spend the whole token budget reasoning and
# return empty content (finish_reason="length"). Only applied when the base URL
# matches, since other providers may reject these fields.
REASONING_DEFAULTS = {
    ("https://api.groq.com/openai/v1", "openai/gpt-oss"): {"reasoning_effort": "low", "max_completion_tokens": 8192},
    ("https://api.groq.com/openai/v1", "qwen/qwen3"): {"reasoning_effort": "none", "max_completion_tokens": 8192},
}


class Settings(BaseSettings):
    DATABASE_URL: str
    # API key for an OpenAI-compatible LLM endpoint (name kept for compatibility).
    # Provider is inferred from the key prefix (see PROVIDER_DEFAULTS) unless
    # LLM_BASE_URL / LLM_MODEL are set explicitly. Keys with any other prefix
    # require both to be set.
    GROQ_API_KEY: str
    LLM_BASE_URL: str | None = None
    LLM_MODEL: str | None = None
    # Optional overrides; when unset, REASONING_DEFAULTS decides.
    LLM_REASONING_EFFORT: str | None = None
    LLM_MAX_COMPLETION_TOKENS: int | None = None
    # Comma-separated browser origins allowed by CORS (the deployed frontend URL).
    CORS_ORIGINS: str = "http://localhost:5173"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.CORS_ORIGINS.split(",") if o.strip()]

    def model_post_init(self, __context) -> None:
        defaults = next(
            (d for prefix, d in PROVIDER_DEFAULTS.items() if self.GROQ_API_KEY.startswith(prefix)),
            None,
        )
        if defaults is None:
            if not (self.LLM_BASE_URL and self.LLM_MODEL):
                known = ", ".join(PROVIDER_DEFAULTS)
                raise ValueError(
                    f"GROQ_API_KEY has an unrecognised prefix (known: {known}). "
                    "Set LLM_BASE_URL and LLM_MODEL in .env for other OpenAI-compatible providers."
                )
            return
        default_url, default_model = defaults
        self.LLM_BASE_URL = self.LLM_BASE_URL or default_url
        self.LLM_MODEL = self.LLM_MODEL or default_model

    @property
    def llm_extra_params(self) -> dict:
        """Provider/model-specific request params merged into each chat request."""
        params = next(
            (
                dict(p)
                for (url, model_prefix), p in REASONING_DEFAULTS.items()
                if self.LLM_BASE_URL.rstrip("/") == url and self.LLM_MODEL.startswith(model_prefix)
            ),
            {},
        )
        if self.LLM_REASONING_EFFORT is not None:
            params["reasoning_effort"] = self.LLM_REASONING_EFFORT
        if self.LLM_MAX_COMPLETION_TOKENS is not None:
            params["max_completion_tokens"] = self.LLM_MAX_COMPLETION_TOKENS
        return params

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore"
    )

@lru_cache
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
