# PayIntel AI

A payment investigation assistant, built step by step while learning AI engineering. All payment data, error codes and runbooks are synthetic.

## Versions

| Version | Status | What it does |
| --- | --- | --- |
| v0 | Done | Payment data service: load, look up and summarise transactions (pandas, pytest) |
| v1 | Done | LLM chatbot and error classifier: `prompt \| model \| structured output`, streaming chat with history, provider swap (Gemini / Ollama), first eval cases |
| v2 | Planned | Hybrid RAG assistant over runbooks (BM25 + vectors + RRF + reranking) |
| v3 | Planned | Investigation agent with tools and MCP |
| v4 | Planned | Memory, human approval, multi-agent |
| v5 | Planned | Capstone: evaluated, traced, guarded, containerised |

## Setup

```bash
uv sync
cp .env.example .env   # then add GOOGLE_API_KEY=... (or set LLM_PROVIDER=ollama)
```

## Run

```bash
uv run python -m payintel_ai.demo basic            # one LLM call: answer, tokens, finish reason
uv run python -m payintel_ai.demo classify TX1002  # classify one failed payment
uv run python -m payintel_ai.demo failed           # classify all failed payments
uv run python -m payintel_ai.demo swap TX1002      # same chain on Gemini and Ollama
uv run python -m payintel_ai.chatbot               # streaming chat with history
uv run python -m payintel_ai.run_evals             # score the classifier on eval cases
uv run pytest -v                                   # offline tests (no API key needed)
```

## Design notes (v1)

- **One model factory** (`llm.py`): the rest of the code never names a provider, so Gemini and Ollama are interchangeable.
- **Source supplied in context**: the classifier looks up the runbook section for the error code and puts it in the prompt, delimited with tags. Unknown codes return `NOT_IN_RUNBOOK` instead of a guess.
- **Prompt-cache friendly**: static instructions first, changing transaction data last.
- **Typed output**: a Pydantic schema with enums for category and severity.
- **Tests vs evals**: pytest uses a stub model to test our code; `run_evals` measures the real model, including a prompt-injection case.
