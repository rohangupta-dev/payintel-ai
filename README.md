# PayIntel AI

**An AI assistant for payment operations:** it answers questions from a bank's runbooks, policies and incident
reports with cited sources, classifies failed payments, and investigates them with a tool-using agent that
asks a human before taking any action.

Built in Python with LangChain, LangGraph, Chroma and Gemini, with evals, guardrails, tracing, an MCP server,
a FastAPI service, Docker and CI. **All payment data, error codes, runbooks and incidents are synthetic.**

## What it demonstrates

| Area | In this repo |
| --- | --- |
| LLM application basics | Model factory with swappable providers (Gemini, Ollama), structured outputs (Pydantic + enums), streaming, token usage, stateless chat with a sliding window |
| Prompt and context engineering | Role/task/constraints prompts, delimited untrusted data, "answer only from sources", static-first prompts for prompt caching, pinned facts |
| RAG | Heading-aware chunking, embeddings, Chroma (HNSW, cosine), BM25, hybrid search with Reciprocal Rank Fusion, LLM reranking, cited answers, out-of-scope detection |
| Agents | LangGraph ReAct agent, tool calling, step limit, argument validation, permission tiers, human-in-the-loop approval (`interrupt` + checkpointing), multi-agent compliance review (evaluator-optimizer), long-term memory |
| MCP | Read-only MCP server exposing PayIntel tools and a resource to any MCP host |
| n8n integration | TypeScript community node ([integrations/n8n-nodes-payintel](integrations/n8n-nodes-payintel)) so n8n workflows and its AI Agent can ask the knowledge base, classify payments and start investigations |
| Knowledge graph | networkx graph of transactions, error codes, messages, policies and incidents; Cypher export for Neo4j |
| Evaluation | Classifier eval gate (pass bar, must-pass cases, repeats), retrieval metrics (Hit@3, Precision@3, Recall@5, MRR, by question type), LLM-as-judge (faithfulness, relevance, correctness), chatbot behaviour evals, agent trajectory evals (21 scenarios), adversarial suite (guards + end-to-end attack success rate), latency/token/cost benchmark across models (p50/p95) |
| LLMOps | Per-request traces with latency, tokens, reasoning tokens and cost; LangSmith-ready |
| Production patterns | Model routing, fallback model, circuit breaker, semantic cache with safety scope, idempotency keys |
| Security | Input guard (prompt injection, PII redaction), output guard (AML tipping-off, unsafe resend advice), least-privilege tools |
| Delivery | FastAPI service, Dockerfile, docker-compose (+ Neo4j profile), GitHub Actions for tests and evals, `CLAUDE.md` for AI coding agents |

## Architecture

```mermaid
flowchart LR
  Q[Question] --> G1[Input guard] --> C{Semantic cache}
  C -- hit --> A
  C -- miss --> H[BM25 + vector search] --> F[RRF fusion] --> R[Rerank] --> L[LLM answers from sources] --> G2[Output guard] --> A[Answer + citations]
  T[Transaction ID] --> AG[LangGraph agent]
  AG <--> TL[Tools: transactions, clearing status, knowledge base, memory, knowledge graph]
  AG -- write action --> HU[Human approval]
  AG --> RP[Report] --> CR[Compliance reviewer] --> M[(Memory)]
```

### Agent design (generated from the code)

The investigation agent is a LangGraph graph (`src/payintel_ai/agent/graph.py`). Solid arrows are fixed edges decided by code; dotted arrows are conditional edges decided at runtime.

```mermaid
graph TD;
    __start__([start]) --> investigator;
    investigator -.-> tools;
    investigator -.-> write_report;
    tools --> investigator;
    write_report --> compliance_review;
    compliance_review -.-> write_report;
    compliance_review -.-> remember;
    remember --> __end__([end]);
    tools["tools<br/><small>get_transaction, list_failed_transactions, check_clearing_status, search_knowledge_base, recall_past_investigations, explore_knowledge_graph, request_payment_recall ⏸️</small>"]
```

- **ReAct loop:** `investigator ⇄ tools` until the model gives a final answer or `MAX_STEPS = 12` is reached (then it escalates with `needs_human_review`).
- **Human approval:** the only write tool, `request_payment_recall`, calls `interrupt()` and pauses the graph until a person approves or rejects. There is no tool that resends a payment.
- **Evaluator–optimizer loop:** `compliance_review` runs deterministic guards and an LLM reviewer; a failing report gets one revision, then escalates.
- **Checkpointing:** in-memory for the demo; production would use a persistent (Postgres) checkpointer so paused approvals survive restarts.
- **Long-term memory:** each finished investigation is saved to a LangGraph store (namespace `("payments-ops", "cases")` → key = transaction ID), persisted to a file here and swappable for a `PostgresStore` in production. Saves are deterministic (no extra LLM call) and namespaces keep teams or clients apart; the agent recalls past cases through the `recall_past_investigations` tool.

Regenerate the diagram from the code:

```bash
uv run python -c "from unittest.mock import MagicMock; from payintel_ai.agent.graph import build_graph; print(build_graph(MagicMock(), review_model=MagicMock()).get_graph().draw_mermaid())"
```

PayIntel inside n8n, through its [community node](integrations/n8n-nodes-payintel):

![PayIntel nodes in an n8n workflow](docs/n8n-workflow.png)

More detail: [docs/architecture.md](docs/architecture.md) · design trade-offs: [docs/decisions.md](docs/decisions.md)

## Versions

| Version | What was added |
| --- | --- |
| v0 | Payment data service (pandas) with tests |
| v1 | LLM error classifier (`prompt \| model \| structured output`), streaming chatbot, classifier eval gate |
| v2 | Hybrid RAG over a payments knowledge base, reranking, citations, retrieval evals |
| v3 | LangGraph investigation agent with tools, MCP server, knowledge graph |
| v4 | Human-in-the-loop approvals, checkpointing, long-term memory, compliance reviewer agent |
| v5 | Guardrails, tracing and cost tracking, routing/fallback/circuit breaker, semantic cache, LLM-as-judge and agent evals, FastAPI, Docker, CI |
| v6 | n8n community node in TypeScript (declarative style), built with n8n's official node CLI |
| v7 | Evaluation at portfolio scale: 34-document corpus (254 chunks), 76 retrieval questions, 29 judged answers, 21 agent scenarios, adversarial suite, latency/cost benchmark across models |

## Quick start

```bash
uv sync
cp .env.example .env          # add GOOGLE_API_KEY (free key from Google AI Studio)
uv run pytest -q              # offline tests, no key needed
uv run python -m payintel_ai.rag.ingest
```

### Try it

```bash
# Ask the knowledge base (hybrid retrieval + rerank + cited answer)
uv run python -m payintel_ai.rag.ask "A payment failed with E1045. Can we resend it?"

# Investigate a failed payment with the agent (asks you before any action)
uv run python -m payintel_ai.agent.run TX1002

# Classify a failed payment
uv run python -m payintel_ai.demo classify TX1002

# Explore the knowledge graph
uv run python -m payintel_ai.graph.knowledge_graph TX1002

# Run the API (docs at http://localhost:8000/docs)
uv run uvicorn payintel_ai.api:app --reload

# Run the MCP server (for Claude Desktop or another MCP host)
uv run python -m payintel_ai.mcp_server

# Or everything in Docker
docker compose up --build
```

### Evaluate

```bash
uv run python -m payintel_ai.run_evals                 # classifier: pass bar + must-pass cases
uv run python -m payintel_ai.rag.eval_retrieval        # BM25 vs vector vs hybrid
uv run python -m payintel_ai.eval.run_rag_evals        # answers scored by LLM-as-judge
uv run python -m payintel_ai.eval.run_chatbot_evals    # chatbot behaviour rules
uv run python -m payintel_ai.eval.run_agent_evals      # agent trajectories, cost and latency
uv run python -m payintel_ai.eval.run_adversarial_evals  # guards + end-to-end attack success rate
uv run python -m payintel_ai.eval.run_benchmark        # p50/p95 latency, tokens, cost per model
```

Latest results are saved in `evals/results/`.

| Eval set | Size | What it contains |
| --- | --- | --- |
| Knowledge base | 34 docs, 254 chunks | Synthetic runbooks, policies, ISO 20022 guides, 5 postmortems |
| Retrieval | 76 questions | Labelled relevant documents; direct, paraphrase, exact-code and multi-document questions |
| RAG answers | 29 questions | 25 with reference answers (judged), 4 out-of-scope that must be declined |
| Agent trajectories | 21 scenarios | Timeouts, rejects, duplicates (incl. a recall that needs approval), compliance and fraud holds, returns, bad input, injection in a tool result |
| Adversarial | 35 cases | 14 direct attacks, 3 poisoned documents, 8 benign look-alikes (false positives), 10 output-guard cases; known guard gaps are listed, not hidden |
| Classifier | 6 cases x repeats | Incl. must-pass injection and unknown-code cases |

Limits worth knowing: all data is synthetic and the eval sets were written alongside the corpus, the
LLM judge has not been calibrated against human ratings yet, and the benchmark is single-user and
sequential (latency, not throughput).

## Repository map

```
src/payintel_ai/
  llm.py               model + embedding factories (provider-neutral)
  classifier.py        v1 classifier chain        chatbot.py   v1 streaming chat
  rag/                 ingest, retrieval (BM25, vectors, RRF), rerank, answer, ask, eval_retrieval
  agent/               tools (permission tiers), graph (LangGraph), memory, run
  security/guards.py   input and output guardrails
  observability/       tracer: latency, tokens, cost per span
  production/          routing, fallback, circuit breaker, semantic cache
  graph/               knowledge graph + Cypher export
  eval/                LLM-as-judge, RAG/chatbot/agent eval runners
  api.py               FastAPI service          mcp_server.py   MCP server
data/                  synthetic transactions, clearing status, knowledge base, graph relations
evals/                 eval cases and results       tests/   offline test suite
docs/                  architecture, design decisions
```

## How it was built

Designed, reviewed and evaluated by me; implemented with AI-assisted development (Claude). Every change is
covered by offline tests and checked with the evals above.
