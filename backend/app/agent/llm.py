"""Groq LLM initialisation.

Kept lazy so the API/server boots fine even without a GROQ_API_KEY — only the
AI-powered endpoints raise a clear error until a key is provided.
"""
import os
from functools import lru_cache

from langchain_groq import ChatGroq

from ..config import settings


class LLMNotConfigured(RuntimeError):
    """Raised when an LLM call is attempted without a configured Groq API key."""


def _ensure_key() -> None:
    if not settings.llm_enabled:
        raise LLMNotConfigured(
            "GROQ_API_KEY is not set. Create a free key at "
            "https://console.groq.com/keys and add it to backend/.env"
        )
    # langchain-groq reads the key from the environment.
    os.environ["GROQ_API_KEY"] = settings.groq_api_key


@lru_cache(maxsize=8)
def get_chat_llm(model: str | None = None, temperature: float = 0.1) -> ChatGroq:
    """Return a cached ChatGroq client for the given model."""
    _ensure_key()
    return ChatGroq(
        model=model or settings.groq_model,
        temperature=temperature,
        max_retries=4,  # ride out transient Groq/network blips during live demos
        timeout=30,
    )
