"""Tools the investigation agent can call, grouped by permission tier.

Harness rule (Day 15): the MODEL decides which tool to call; the HARNESS decides
what it is allowed to do. Permissions live here, in code, not in the prompt.

  READ      - safe, no side effects: the agent may call them freely
  APPROVAL  - change something: a human must approve each call (human-in-the-loop)
  BLOCKED   - never exposed to the model at all (e.g. resending a payment)
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.tools import tool
from langgraph.types import interrupt

from payintel_ai import payment_service
from payintel_ai.agent import memory

TRANSACTIONS_PATH = "data/transactions.csv"
CLEARING_PATH = "data/clearing_status.json"
ACTIONS_LOG = "data/actions_log.jsonl"
TX_ID = re.compile(r"^TX\d{4}$")

_retriever = None  # loaded on first use: building it needs the RAG indexes


def _valid_id(transaction_id: str) -> str | None:
    """Argument validation: the harness checks the model's arguments before running anything."""
    tx = transaction_id.strip().upper()
    return tx if TX_ID.match(tx) else None


def _retrieve(question: str, k: int = 3):
    global _retriever
    if _retriever is None:
        from payintel_ai.rag.retrieval import load_retriever

        _retriever = load_retriever()
    return _retriever.retrieve(question, k=k, mode="hybrid")


# ---------------------------------------------------------------- READ tools


@tool
def get_transaction(transaction_id: str) -> str:
    """Look up one payment by ID (format TX1234). Returns amount, currency, status and error code."""
    tx = _valid_id(transaction_id)
    if tx is None:
        return f"Invalid transaction ID '{transaction_id}'. Expected format TX followed by 4 digits."
    row = payment_service.get_transaction(TRANSACTIONS_PATH, tx)
    return json.dumps(row, default=str) if row else f"Transaction {tx} not found."


@tool
def list_failed_transactions() -> str:
    """List all payments with status FAILED, with their error codes."""
    rows = payment_service.get_failed_transactions(TRANSACTIONS_PATH)
    return json.dumps([{k: r[k] for k in ("transaction_id", "amount", "error_code")} for r in rows], default=str)


@tool
def check_clearing_status(transaction_id: str) -> str:
    """Ask the clearing system for a payment's real status (ACSC settled, PDNG pending, RJCT rejected).
    Always use this before concluding whether a timed-out payment settled."""
    tx = _valid_id(transaction_id)
    if tx is None:
        return f"Invalid transaction ID '{transaction_id}'."
    status = json.loads(Path(CLEARING_PATH).read_text(encoding="utf-8")).get(tx)
    return json.dumps(status) if status else f"No clearing record for {tx}."


@tool
def search_knowledge_base(question: str) -> str:
    """Search runbooks, policies, ISO 20022 guide and incident postmortems. Returns numbered passages with sources."""
    chunks = _retrieve(question)
    return "\n\n".join(
        f"[{i}] ({c.metadata['source']} > {c.metadata.get('section', '')})\n{c.page_content}"
        for i, c in enumerate(chunks, start=1)
    )


@tool
def recall_past_investigations(query: str) -> str:
    """Search summaries of earlier investigations (long-term memory) for similar cases."""
    hits = memory.search(query)
    return json.dumps(hits) if hits else "No similar past investigations found."


_graph = None


@tool
def explore_knowledge_graph(entity: str) -> str:
    """Find what an entity is connected to: an error code (E1045), a transaction (TX1002),
    a message type (camt.056) or an incident. Use it for 'what else is affected / what caused this'."""
    global _graph
    from payintel_ai.graph.knowledge_graph import build_graph, explore

    if _graph is None:
        _graph = build_graph()
    triples = explore(_graph, entity.strip(), depth=2)
    if not triples:
        return f"'{entity}' is not in the knowledge graph."
    return "\n".join(f"({s}) -[{r}]-> ({o})" for s, r, o in triples)


# ---------------------------------------------------------------- APPROVAL tools


@tool
def request_payment_recall(transaction_id: str, reason: str) -> str:
    """Request a recall (camt.056) of a settled payment, e.g. a confirmed duplicate.
    Requires human approval before anything is sent."""
    tx = _valid_id(transaction_id)
    if tx is None:
        return f"Invalid transaction ID '{transaction_id}'."

    # Human-in-the-loop: the graph pauses here, saves its state (checkpoint),
    # and waits until a person resumes it with an approve/reject decision.
    decision = interrupt({"action": "request_payment_recall", "transaction_id": tx, "reason": reason})

    if not (isinstance(decision, dict) and decision.get("approved")):
        return f"Recall of {tx} was NOT approved by the operator. Do not retry it."

    entry = {
        "time": datetime.now(timezone.utc).isoformat(),
        "action": "camt.056 recall requested (simulated)",
        "transaction_id": tx,
        "reason": reason,
        "approved_by": decision.get("approver", "operator"),
        "idempotency_key": f"recall-{tx}",  # a repeat of the same request has no extra effect
    }
    log = Path(ACTIONS_LOG)
    existing = log.read_text(encoding="utf-8") if log.exists() else ""
    if f'"idempotency_key": "recall-{tx}"' in existing:
        return f"Recall for {tx} was already requested earlier (idempotent: nothing sent twice)."
    with log.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return f"Recall request for {tx} recorded (simulated camt.056), approved by {entry['approved_by']}."


# ---------------------------------------------------------------- permission tiers

READ_TOOLS = [
    get_transaction, list_failed_transactions, check_clearing_status,
    search_knowledge_base, recall_past_investigations, explore_knowledge_graph,
]
APPROVAL_TOOLS = [request_payment_recall]
BLOCKED_ACTIONS = {"resend_payment", "release_sanctions_hold", "modify_payment"}  # never given to the model

ALL_TOOLS = READ_TOOLS + APPROVAL_TOOLS
PERMISSIONS = {t.name: "READ" for t in READ_TOOLS} | {t.name: "APPROVAL" for t in APPROVAL_TOOLS}
