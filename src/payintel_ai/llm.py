"""One place to create the chat model, so the rest of the code never names a provider.

This is the "common chat model interface" in practice: every provider class
(ChatGoogleGenerativeAI, ChatOllama, ...) has the same methods (invoke, stream,
with_structured_output), so swapping provider is one setting, not a code change.
"""

import os
import warnings

from dotenv import load_dotenv
from langchain_core.language_models.chat_models import BaseChatModel

# Model IDs change over time. Check the exact ID in Google AI Studio and
# override it in .env with GEMINI_MODEL=... if this one is retired.
DEFAULT_GEMINI_MODEL = "gemini-3.6-flash"
DEFAULT_OLLAMA_MODEL = "llama3.2"

# Reasoning models (like gemini-3.6-flash) use fixed sampling and ignore temperature.
# LangChain warns on every call; we know, so silence just that one warning.
# Consistency comes from structured outputs + evals, not from temperature.
warnings.filterwarnings("ignore", message=".*uses fixed sampling defaults.*")


def get_chat_model(provider: str | None = None, temperature: float = 0.0, model: str | None = None) -> BaseChatModel:
    """Return a chat model for the chosen provider ("gemini" or "ollama").

    The provider comes from the argument, else LLM_PROVIDER in .env, else "gemini".
    Temperature defaults to 0: PayIntel classifies and reports, it doesn't write poems.
    `model` overrides the model name (used by model routing, see production/routing.py).
    """
    load_dotenv()  # reads GOOGLE_API_KEY (and optional settings) from .env
    provider = (provider or os.getenv("LLM_PROVIDER", "gemini")).lower()

    if provider == "gemini":
        # Imported here so the project still runs if only Ollama is installed.
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=model or os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
            temperature=temperature,
            max_retries=2,  # LangChain retries transient errors (e.g. 429, 5xx) for us
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=model or os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL),
            temperature=temperature,
        )

    raise ValueError(f"Unknown LLM provider '{provider}'. Use 'gemini' or 'ollama'.")


DEFAULT_GEMINI_EMBEDDING_MODEL = "gemini-embedding-001"
DEFAULT_OLLAMA_EMBEDDING_MODEL = "nomic-embed-text"


def get_embeddings(provider: str | None = None):
    """Return an embedding model (text -> dense vector) for the chosen provider.

    Documents and questions MUST be embedded with the same model. Changing the
    embedding model means re-running ingestion, because vectors from different
    models are not comparable.
    """
    load_dotenv()
    provider = (provider or os.getenv("EMBEDDING_PROVIDER") or os.getenv("LLM_PROVIDER", "gemini")).lower()

    if provider == "gemini":
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        return GoogleGenerativeAIEmbeddings(
            model=os.getenv("EMBEDDING_MODEL", DEFAULT_GEMINI_EMBEDDING_MODEL)
        )

    if provider == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(model=os.getenv("OLLAMA_EMBEDDING_MODEL", DEFAULT_OLLAMA_EMBEDDING_MODEL))

    raise ValueError(f"Unknown embedding provider '{provider}'. Use 'gemini' or 'ollama'.")
