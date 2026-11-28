"""Tracing: record every LLM and tool call with latency, tokens and estimated cost.

Day 14 (LLMOps). Every request gets a trace ID; each step inside it (model call,
tool call) is logged as a span to logs/traces.jsonl. That answers the production
questions: where did the time go, what did it cost, which tool failed?

For a hosted UI, LangSmith tracing needs no code change: set
LANGSMITH_TRACING=true and LANGSMITH_API_KEY=... in .env. This local tracer
shows what such tools record, and works without any account.
"""

import json
import os
import time
import uuid
from pathlib import Path
from typing import Any

from langchain_core.callbacks import BaseCallbackHandler

TRACE_PATH = "logs/traces.jsonl"

# Illustrative prices in USD per 1M tokens. Replace with your provider's real prices.
PRICES_PER_MILLION = {"input": float(os.getenv("PRICE_INPUT_PER_M", "0.50")), "output": float(os.getenv("PRICE_OUTPUT_PER_M", "3.00"))}


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Cost = input x input price + output x output price (reasoning tokens count as output)."""
    return (input_tokens * PRICES_PER_MILLION["input"] + output_tokens * PRICES_PER_MILLION["output"]) / 1_000_000


class Tracer(BaseCallbackHandler):
    """Pass as callbacks=[Tracer()] in a chain or graph's config."""

    def __init__(self, name: str = "request", path: str = TRACE_PATH):
        self.trace_id = uuid.uuid4().hex[:12]
        self.name = name
        self.path = path
        self.spans: list[dict] = []
        self._open: dict[Any, dict] = {}
        self.started = time.perf_counter()

    # --- LLM calls
    def on_chat_model_start(self, serialized, messages, *, run_id, **kwargs):
        model = (kwargs.get("invocation_params") or {}).get("model") or (serialized or {}).get("name", "llm")
        self._open[run_id] = {"type": "llm", "name": str(model), "start": time.perf_counter()}

    def on_llm_end(self, response, *, run_id, **kwargs):
        span = self._open.pop(run_id, None)
        if span is None:
            return
        usage = {}
        try:
            usage = response.generations[0][0].message.usage_metadata or {}
        except (AttributeError, IndexError):
            pass
        span.update(
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            reasoning_tokens=(usage.get("output_token_details") or {}).get("reasoning", 0),
        )
        span["cost_usd"] = round(estimate_cost(span["input_tokens"], span["output_tokens"]), 6)
        self._close(span)

    def on_llm_error(self, error, *, run_id, **kwargs):
        span = self._open.pop(run_id, None)
        if span:
            span["error"] = f"{type(error).__name__}: {error}"[:200]
            self._close(span)

    # --- tool calls
    def on_tool_start(self, serialized, input_str, *, run_id, **kwargs):
        self._open[run_id] = {"type": "tool", "name": (serialized or {}).get("name", "tool"), "start": time.perf_counter(), "input": str(input_str)[:200]}

    def on_tool_end(self, output, *, run_id, **kwargs):
        span = self._open.pop(run_id, None)
        if span:
            self._close(span)

    def on_tool_error(self, error, *, run_id, **kwargs):
        span = self._open.pop(run_id, None)
        if span:
            span["error"] = f"{type(error).__name__}: {error}"[:200]
            self._close(span)

    # --- helpers
    def _close(self, span: dict) -> None:
        span["latency_ms"] = round((time.perf_counter() - span.pop("start")) * 1000)
        self.spans.append(span)

    def summary(self) -> dict:
        llm = [s for s in self.spans if s["type"] == "llm"]
        return {
            "trace_id": self.trace_id,
            "name": self.name,
            "total_ms": round((time.perf_counter() - self.started) * 1000),
            "llm_calls": len(llm),
            "tool_calls": sum(s["type"] == "tool" for s in self.spans),
            "input_tokens": sum(s.get("input_tokens", 0) for s in llm),
            "output_tokens": sum(s.get("output_tokens", 0) for s in llm),
            "reasoning_tokens": sum(s.get("reasoning_tokens", 0) for s in llm),
            "cost_usd": round(sum(s.get("cost_usd", 0) for s in llm), 6),
            "errors": [s["error"] for s in self.spans if "error" in s],
        }

    def save(self) -> dict:
        """Append the whole trace (summary + spans) to logs/traces.jsonl and return the summary."""
        summary = self.summary()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with Path(self.path).open("a", encoding="utf-8") as f:
            f.write(json.dumps({**summary, "spans": self.spans}) + "\n")
        return summary
