# PayIntel AI architecture

PayIntel answers payment-operations questions from a knowledge base and investigates failed
payments with a tool-using agent. All data is synthetic.

## Components

```mermaid
flowchart TB
  subgraph Clients
    API[FastAPI /ask /classify /investigations]
    CLI[CLI: ask, agent.run, chatbot]
    MCPH[MCP hosts: Claude Desktop, IDEs, other agents]
  end

  subgraph Safety[security/]
    IG[Input guard: injection patterns, PII redaction, length]
    OG[Output guard: tipping-off, unconditional resend]
  end

  subgraph Prod[production/]
    SC[Semantic cache]
    RT[Model routing: fast vs main model]
    FB[Fallback model + circuit breaker]
  end

  subgraph RAG[rag/]
    BM[BM25 keyword index]
    VS[(Chroma vector store, HNSW, cosine)]
    RRF[RRF fusion]
    RR[LLM reranker]
    GEN[Grounded answer with citations]
  end

  subgraph Agent[agent/ - LangGraph]
    INV[Investigator: ReAct tool loop]
    TOOLS[Tools: READ / APPROVAL tiers]
    HITL[Human approval: interrupt + checkpoint]
    REP[Structured report]
    REV[Compliance reviewer agent + guards]
    MEM[(Long-term memory)]
  end

  KG[graph/: knowledge graph, networkx, Cypher export]
  MCPS[mcp_server.py: READ tools over MCP]
  OBS[observability/: traces, tokens, cost, latency]

  API --> IG --> SC --> BM & VS --> RRF --> RR --> GEN --> OG
  API --> INV
  CLI --> INV
  INV <--> TOOLS
  TOOLS --> HITL
  TOOLS --> KG
  TOOLS --> BM
  INV --> REP --> REV --> MEM
  MCPH --> MCPS --> TOOLS
  RT -.-> GEN & INV & RR
  FB -.-> GEN
  OBS -.-> API & INV
```

## Request flows

**Ask (RAG):** input guard (block injection, redact PII) → semantic cache (skip if the question names a
transaction or account) → hybrid retrieval: BM25 + vector search, fused with RRF → LLM rerank, top 10 → 4
→ answer from numbered sources with citations, or `in_knowledge_base: false` → output guard → cache clean answers.

**Investigate (agent):** investigator loops over READ tools (transaction, clearing status, knowledge base,
memory, knowledge graph) up to a step limit → any write action (`request_payment_recall`) pauses the graph
for human approval and resumes from the checkpoint → structured report → compliance review (deterministic
guards + reviewer LLM), one revision allowed, else escalated → summary saved to long-term memory.

**Indexing:** `data/kb/*.md` → split by markdown heading, then by size (800 chars, 100 overlap) →
`chunks.json` for BM25 + embeddings into Chroma. Rebuilt whenever documents change.

## Quality and operations

| Concern | How |
| --- | --- |
| Correctness of our code | Offline pytest suite with stub models (`tests/`), run in CI on every push |
| Model quality | Evals in `evals/`: classifier exact-match with pass bar and must-pass cases; retrieval Hit@3 / Recall@5 / MRR; RAG answers scored by LLM-as-judge; chatbot behaviour rules; agent trajectories |
| Release gating | Eval runners exit non-zero below the bar; `evals.yml` runs them in GitHub Actions |
| Observability | Every request has a trace ID; spans record latency, tokens, reasoning tokens, cost (`logs/traces.jsonl`); LangSmith via env vars |
| Cost | Routing to a fast model for classify/rerank/judge; semantic cache; small rerank top-n; max steps |
| Reliability | Retries in the client, fallback model, circuit breaker, idempotency keys on actions |
| Security | Input/output guards, delimited untrusted data, permission tiers in code, human approval, read-only MCP |
