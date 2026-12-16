# Design decisions (lightweight ADRs)

Each entry: the decision, the alternatives considered, and why.

## 1. RAG instead of fine-tuning for bank knowledge
Runbooks, policies and incidents change often and must be cited. RAG keeps knowledge outside the model:
update a document, re-index, done, with sources for audit. Fine-tuning (SFT, LoRA/QLoRA) bakes facts into
weights, goes stale, can't cite, and costs a training run per change. Fine-tuning would only be considered
for style or format consistency, or for distilling a smaller model, never for facts.

## 2. Hybrid retrieval (BM25 + vectors, fused with RRF)
Payments text is full of exact identifiers (E1045, pacs.004, RJCT, AC04) that dense embeddings handle
poorly, while users ask in plain language that keyword search misses. Running both and fusing with
Reciprocal Rank Fusion needs no score calibration, since it uses ranks only. Measured in
`evals/results/retrieval_latest.json`.

## 3. Heading-aware chunking
Split on markdown headings first so one chunk never mixes two error codes, then by size with overlap.
Chunks carry source and section metadata for citations and for evaluation by source.

## 4. LLM-as-reranker rather than a cross-encoder
Keeps dependencies light (no local model download) and uses the fast model tier. In production, a dedicated
cross-encoder reranker is cheaper and faster per query; it is a drop-in replacement for `rag/rerank.py`.

## 5. Chroma as the vector store
Embedded, file-based, HNSW index, no server to run: right for a single-service project. At bank scale the
choice would be pgvector (reuse Postgres operations and access control) or a managed vector DB, decided on
filtering needs, data residency and operational fit.

## 6. LangGraph for the agent
Explicit state, conditional edges, checkpointing and `interrupt()` for human approval are exactly what a
controlled payments agent needs. Lighter SDKs (OpenAI Agents SDK, Claude Agent SDK, Pydantic AI) are simpler
for single-provider agents; CrewAI suits quick multi-agent demos; Microsoft Agent Framework fits Azure/.NET
estates. Business logic stays in plain Python tools so the framework stays replaceable.

## 7. Permissions in code, human approval for writes
The model proposes; the harness disposes. Tools have tiers (READ, APPROVAL, BLOCKED). Resending or releasing
payments is not a tool at all. Recalls need explicit human approval via `interrupt()` and carry an idempotency
key, so a resume or retry can't act twice. Prompt instructions alone are not a control (prompt injection).

## 8. MCP server is read-only
MCP makes the tools reusable by any host (N + M instead of N × M integrations). Because hosts outside PayIntel
don't run its approval flow, write actions are not published over MCP.

## 9. Evaluator-optimizer for reports (multi-agent)
A second agent reviews each report for tipping-off, unsupported claims and unsafe resend advice, backed by
deterministic guards. One revision is allowed; if it still fails, the report is escalated
(`needs_human_review`), never silently passed.

## 10. Model routing, fallback and a circuit breaker
Classification, reranking and judging run on a fast model; answering and investigating on the main model.
Reasoning models bill hidden thinking tokens, so routing simple tasks away from them matters for cost. On
provider errors (503, 429) the call falls back to another model; after repeated failures a circuit breaker
skips the primary for a cooldown.

## 11. Semantic cache with strict scope
Only general knowledge questions are cached. Questions naming a transaction or account are never cached:
"Why did TX1002 fail?" and "Why did TX1003 fail?" are semantically close but need different answers. The cache
key includes model and prompt version; entries expire.

## 12. Evals as release gates
Tests check our code with stubbed models; evals check model behaviour with the real model. Eval runners exit
non-zero below their bar (overall threshold plus must-pass cases), so CI can block a prompt or model change that
lowers quality. Rule-based scoring first; LLM-as-judge only where rules can't judge free text.

## 13. Knowledge graph next to vector search
Questions about connections ("what else failed with this error, which incident caused it, what followed?")
need relationship hops that similarity search can't do reliably. A small networkx graph serves this as an
agent tool and exports to Cypher for Neo4j.

## 14. Long-term memory: LangGraph store, deterministic saves, no LangMem (yet)
Short-term memory is the checkpointer (one thread per investigation); long-term memory is a LangGraph store
shared across investigations, organised by namespace (team or client) so memories never leak between them.
We already know what is worth remembering (the report's summary and root cause), so saves are plain code:
no extra LLM calls, and auditable. Search is keyword overlap because the store is small and full of exact codes
and IDs; a vector index is added only if evals show paraphrased cases being missed. We considered LangMem
(LLM-driven extraction and consolidation): not needed while memories are known in advance, it adds LLM cost and
is pre-1.0; we'd revisit it for free-form conversational memory. The store is persisted to a JSON-lines file in
this single-service project; production would pass a PostgresStore, with TTLs, provenance and deletion for GDPR.
