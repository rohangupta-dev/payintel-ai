# CLAUDE.md: instructions for AI coding agents working on PayIntel

PayIntel AI is a learning and portfolio project: a payment investigation assistant for a
(synthetic) bank, built with Python, LangChain, LangGraph, Chroma and Gemini.

## Rules

- **Synthetic data only.** Never add real customer, account, card or bank data, anywhere.
- **Never commit `.env`** or any key. Settings go in `.env.example` without values.
- **Tests must pass:** run `uv run pytest -q` before finishing any change. Tests are offline
  and must stay that way: stub the model (see `tests/test_classifier.py`, `tests/test_agent.py`).
- **Model access only through `llm.py`** (`get_chat_model`, `get_embeddings`) or
  `production/routing.py` (`model_for`). Never import a provider class elsewhere.
- **Permissions live in code:** new agent tools go in `agent/tools.py` with a tier
  (READ / APPROVAL / BLOCKED). Anything that changes state needs `interrupt()` approval and an
  idempotency key. Never expose APPROVAL or BLOCKED actions over MCP.
- **Prompts:** static instructions first, changing data last (prompt caching). Delimit
  retrieved or user data with tags and state that it is data, not instructions.
- **Structured outputs** use Pydantic models with enums for fixed values.
- **Prompt, model or retriever changes** must be checked with the evals in `evals/`
  (see README), not only with unit tests.
- Keep code readable for a learner: short docstrings saying what and why.

## Layout

- `src/payintel_ai/` application code: `rag/`, `agent/`, `security/`, `observability/`,
  `production/`, `graph/`, `eval/`, `api.py`, `mcp_server.py`
- `data/` synthetic data and knowledge base; `data/index/` is generated (git-ignored)
- `evals/` eval cases and saved results; `tests/` offline tests; `docs/` architecture and decisions
