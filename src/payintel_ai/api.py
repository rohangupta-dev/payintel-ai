"""PayIntel HTTP API (FastAPI). Interactive docs at http://localhost:8000/docs

Run:  uv run uvicorn payintel_ai.api:app --reload

Endpoints:
  GET  /health
  POST /classify                         {"transaction_id": "TX1002"}
  POST /ask                              {"question": "..."}   RAG answer with citations
  POST /investigations                   {"transaction_id": "TX1002"}   start the agent
  POST /investigations/{thread_id}/decision   {"approved": true, "approver": "name"}

Every request passes the input guard, gets a trace ID (returned in the
X-Trace-Id header), and is traced for latency, tokens and cost.
"""

import uuid
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from langgraph.types import Command
from pydantic import BaseModel

from payintel_ai.observability.tracer import Tracer
from payintel_ai.security.guards import check_input, check_resend_advice, remove_untrusted_links

PROMPT_VERSION = "rag-answer-v1"

app = FastAPI(title="PayIntel AI", version="0.5.0", description="Payment investigation assistant (synthetic data)")


# ---------- request/response models (the API contract)

class ClassifyRequest(BaseModel):
    transaction_id: str


class AskRequest(BaseModel):
    question: str


class Source(BaseModel):
    n: int
    file: str
    section: str


class AskResponse(BaseModel):
    answer: str
    in_knowledge_base: bool
    sources: list[Source]
    cached: bool
    model_used: str
    guard_notes: list[str]
    trace: dict


class InvestigateRequest(BaseModel):
    transaction_id: str


class Decision(BaseModel):
    approved: bool
    approver: str = "operator"


# ---------- lazily created components (no API key needed just to import the app)

@lru_cache
def retriever():
    from payintel_ai.rag.retrieval import load_retriever

    return load_retriever()


@lru_cache
def semantic_cache():
    from payintel_ai.llm import get_embeddings
    from payintel_ai.production.routing import model_name_for
    from payintel_ai.production.semantic_cache import SemanticCache

    return SemanticCache(get_embeddings(), namespace=f"{model_name_for('answer')}:{PROMPT_VERSION}")


@lru_cache
def investigation_graph():
    from payintel_ai.agent.graph import build_graph
    from payintel_ai.production.routing import model_for

    return build_graph(model_for("investigate"), review_model=model_for("judge"))


# ---------- endpoints

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/classify")
def classify(req: ClassifyRequest) -> dict:
    from payintel_ai.classifier import classify_transaction
    from payintel_ai.production.routing import model_for

    tracer = Tracer("classify")
    try:
        result = classify_transaction(req.transaction_id.upper(), model_for("classify"))
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error))
    return {**result.model_dump(), "trace": tracer.save()}


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    from payintel_ai.production.routing import fallback_model, invoke_with_fallback, model_for
    from payintel_ai.rag.answer import build_answer_chain, format_sources
    from payintel_ai.rag.rerank import rerank

    guard = check_input(req.question)
    if not guard.allowed:
        raise HTTPException(status_code=400, detail={"error": "blocked by input guard", "issues": guard.issues})
    question = guard.text  # PII already redacted

    cached, _similarity = semantic_cache().get(question)
    if cached is not None:
        return AskResponse(**{**cached, "cached": True, "trace": {"cache": "hit"}})

    tracer = Tracer("ask")
    candidates = retriever().retrieve(question, k=10, mode="hybrid")
    chunks = rerank(question, candidates, model_for("rerank"), top_n=4)
    result, model_used = invoke_with_fallback(
        lambda m: build_answer_chain(m).with_config(callbacks=[tracer]),
        {"sources": format_sources(chunks), "question": question},
        primary=model_for("answer"),
        fallback=fallback_model(),
    )

    links = remove_untrusted_links(result.answer)
    result.answer = links.text
    notes = guard.issues + links.issues + check_resend_advice(result.answer).issues
    sources = [
        Source(n=n, file=chunks[n - 1].metadata["source"], section=chunks[n - 1].metadata.get("section", ""))
        for n in result.cited_sources if 1 <= n <= len(chunks)
    ]
    body = {
        "answer": result.answer,
        "in_knowledge_base": result.in_knowledge_base,
        "sources": [s.model_dump() for s in sources],
        "model_used": model_used,
        "guard_notes": notes,
    }
    if result.in_knowledge_base and not notes:
        semantic_cache().put(question, body)  # only cache clean, grounded answers
    return AskResponse(**body, cached=False, trace=tracer.save())


def _investigation_status(thread_id: str) -> dict:
    state = investigation_graph().get_state({"configurable": {"thread_id": thread_id}})
    if state.interrupts:
        return {"thread_id": thread_id, "status": "needs_approval", "request": state.interrupts[0].value}
    values = state.values
    return {"thread_id": thread_id, "status": "completed", "report": values.get("report"), "review": values.get("review")}


@app.post("/investigations")
def start_investigation(req: InvestigateRequest) -> dict:
    from payintel_ai.agent.graph import initial_state

    tx = req.transaction_id.upper()
    thread_id = f"{tx}-{uuid.uuid4().hex[:8]}"
    tracer = Tracer(f"investigate {tx}")
    config = {"configurable": {"thread_id": thread_id}, "callbacks": [tracer], "recursion_limit": 40}
    investigation_graph().invoke(initial_state(tx), config)
    return {**_investigation_status(thread_id), "trace": tracer.save()}


@app.post("/investigations/{thread_id}/decision")
def decide(thread_id: str, decision: Decision) -> dict:
    status = _investigation_status(thread_id)
    if status["status"] != "needs_approval":
        raise HTTPException(status_code=409, detail="This investigation is not waiting for approval")
    tracer = Tracer(f"resume {thread_id}")
    config = {"configurable": {"thread_id": thread_id}, "callbacks": [tracer], "recursion_limit": 40}
    investigation_graph().invoke(Command(resume=decision.model_dump()), config)
    return {**_investigation_status(thread_id), "trace": tracer.save()}
