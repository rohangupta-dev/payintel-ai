"""Model routing, fallback and a circuit breaker (production patterns 1 and 5).

Routing: send each task to the cheapest model that meets its quality bar.
  - classify, judge, rerank -> a fast, cheap model (no long reasoning needed)
  - answer, investigate     -> the main model
Always keep a default, and evaluate routing decisions like any other change.

Fallback: if the primary model keeps failing (503 overload, 429 rate limit,
timeouts), switch to a fallback model instead of failing the user.
Circuit breaker: after repeated failures, stop calling the primary for a cooldown
period, so we don't hammer a struggling provider or make every user wait for timeouts.
"""

import os
import time

from payintel_ai.llm import DEFAULT_GEMINI_MODEL, get_chat_model

FAST_TASKS = {"classify", "judge", "rerank"}
DEFAULT_FAST_MODEL = "gemini-3.5-flash-lite"


def model_name_for(task: str) -> str:
    """Which model a task should use. Configurable through .env."""
    if task in FAST_TASKS:
        return os.getenv("GEMINI_FAST_MODEL", DEFAULT_FAST_MODEL)
    return os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)


def model_for(task: str):
    """A chat model for this task. Routing applies to Gemini; Ollama uses its one local model."""
    provider = os.getenv("LLM_PROVIDER", "gemini")
    if provider == "gemini":
        return get_chat_model("gemini", model=model_name_for(task))
    return get_chat_model(provider)


def fallback_model():
    """The model used when the primary is failing. Configurable; defaults to the fast Gemini model."""
    provider = os.getenv("FALLBACK_PROVIDER", "gemini")
    if provider == "gemini":
        return get_chat_model("gemini", model=os.getenv("GEMINI_FALLBACK_MODEL", DEFAULT_FAST_MODEL))
    return get_chat_model(provider)


class CircuitBreaker:
    """Closed = calls go through. Open = skip the primary until the cooldown ends."""

    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 60.0):
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.failures = 0
        self.opened_at: float | None = None

    @property
    def is_open(self) -> bool:
        if self.opened_at is None:
            return False
        if time.monotonic() - self.opened_at >= self.cooldown_seconds:
            self.opened_at, self.failures = None, 0  # half-open: give the primary another chance
            return False
        return True

    def record_success(self) -> None:
        self.failures, self.opened_at = 0, None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.opened_at = time.monotonic()


_breaker = CircuitBreaker()


def invoke_with_fallback(build_chain, inputs: dict, primary, fallback, breaker: CircuitBreaker = _breaker):
    """Run build_chain(model).invoke(inputs) on the primary model, or on the fallback.

    Returns (result, model_used) so callers can log which model answered.
    """
    if not breaker.is_open:
        try:
            result = build_chain(primary).invoke(inputs)
            breaker.record_success()
            return result, "primary"
        except Exception:  # provider errors: 503, 429 after retries, timeouts
            breaker.record_failure()
    return build_chain(fallback).invoke(inputs), "fallback"
