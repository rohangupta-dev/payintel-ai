"""Long-term (episodic) memory: summaries of past investigations, kept across sessions.

Short-term memory is the conversation state inside one investigation, kept by the
LangGraph checkpointer (one thread per investigation). Long-term memory is shared
across investigations and lives in a LangGraph *store*: a key-value memory organised
by namespace -> key -> value.

    namespace ("payments-ops", "cases")  key "TX1002"  value {"summary": ..., "root_cause": ...}

Namespaces scope memory (per team or client), so one team's cases never show up in
another team's search. Saves are deterministic (the report already contains the
summary and root cause), so remembering costs no extra LLM calls.

Backend: an InMemoryStore, persisted to a JSON-lines file so memory survives restarts
in this single-service project. In production, pass a PostgresStore to configure_store();
nothing else changes. Search is keyword overlap: the store is small and full of exact
codes and IDs, so it doesn't need a vector index (see docs/decisions.md #14).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

from langgraph.store.base import BaseStore
from langgraph.store.memory import InMemoryStore

MEMORY_PATH = "data/memory/investigations.jsonl"
CASES = ("payments-ops", "cases")  # default namespace: episodic memory of investigations

_store: BaseStore | None = None
_store_path: str | None = None
_persist = True  # False when a production store (e.g. PostgresStore) is configured


def configure_store(store: BaseStore) -> None:
    """Use an external store (e.g. PostgresStore in production) instead of the file-backed default."""
    global _store, _store_path, _persist
    _store, _store_path, _persist = store, None, False


def _load(path: str) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def get_store(path: str | None = None) -> BaseStore:
    """The long-term memory store. The default is rebuilt from the file once per path."""
    global _store, _store_path
    path = path or MEMORY_PATH
    if not _persist:
        return _store
    if _store is None or _store_path != path:
        _store, _store_path = InMemoryStore(), path
        for record in _load(path):  # later lines win: the latest investigation of a transaction
            _store.put(tuple(record.get("namespace", CASES)), record["transaction_id"], record)
    return _store


def save(transaction_id: str, summary: str, root_cause: str,
         path: str | None = None, namespace: tuple[str, ...] = CASES) -> None:
    """Remember one finished investigation (deterministic: no LLM call)."""
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "namespace": list(namespace),
        "transaction_id": transaction_id,
        "summary": summary,
        "root_cause": root_cause,
    }
    get_store(path).put(namespace, transaction_id, record)
    if _persist:
        p = Path(path or MEMORY_PATH)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


def search(query: str, k: int = 3, path: str | None = None,
           namespace: tuple[str, ...] = CASES) -> list[dict]:
    """Return up to k past investigations in this namespace that share words with the query."""
    from payintel_ai.rag.retrieval import tokenize

    stopwords = {"the", "a", "an", "of", "to", "and", "in", "for", "on", "with", "was", "is"}
    query_words = set(tokenize(query)) - stopwords
    scored = []
    for item in get_store(path).search(namespace, limit=10_000):
        record = item.value
        words = set(tokenize(f"{record['transaction_id']} {record['summary']} {record['root_cause']}"))
        overlap = len(query_words & words)
        if overlap:
            scored.append((overlap, record))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [record for _, record in scored[:k]]
