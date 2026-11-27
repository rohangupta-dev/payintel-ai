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


def get_chat_model(provider: str | None = None, temperature: float = 0.0) -> BaseChatModel:
    """Return a chat model for the chosen provider ("gemini" or "ollama").

    The provider comes from the argument, else LLM_PROVIDER in .env, else "gemini".
    Temperature defaults to 0: PayIntel classifies and reports, it doesn't write poems.
    """
    load_dotenv()  # reads GOOGLE_API_KEY (and optional settings) from .env
    provider = (provider or os.getenv("LLM_PROVIDER", "gemini")).lower()

    if provider == "gemini":
        # Imported here so the project still runs if only Ollama is installed.
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL),
            temperature=temperature,
            max_retries=2,  # LangChain retries transient errors (e.g. 429, 5xx) for us
        )

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL),
            temperature=temperature,
        )

    raise ValueError(f"Unknown LLM provider '{provider}'. Use 'gemini' or 'ollama'.")
