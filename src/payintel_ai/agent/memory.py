"""Long-term (episodic) memory: summaries of past investigations, kept across sessions.

Short-term memory is the conversation state inside one investigation, kept by the
LangGraph checkpointer. Long-term memory survives between investigations: after each
one we save a short summary, and future investigations can search it
("have we seen this before?"). Stored as JSON lines; searched by shared keywords
(a memory store this small does not need a vector index).
"""

import json
from datetime import datetime, timezone
from pathlib import Path

MEMORY_PATH = "data/memory/investigations.jsonl"


def _load(path: str = MEMORY_PATH) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]


def save(transaction_id: str, summary: str, root_cause: str, path: str = MEMORY_PATH) -> None:
    """Remember one finished investigation."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    record = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "transaction_id": transaction_id,
        "summary": summary,
        "root_cause": root_cause,
    }
    with Path(path).open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def search(query: str, k: int = 3, path: str = MEMORY_PATH) -> list[dict]:
    """Return up to k past investigations that share words with the query."""
    from payintel_ai.rag.retrieval import tokenize

    stopwords = {"the", "a", "an", "of", "to", "and", "in", "for", "on", "with", "was", "is"}
    query_words = set(tokenize(query)) - stopwords
    scored = []
    for record in _load(path):
        words = set(tokenize(f"{record['transaction_id']} {record['summary']} {record['root_cause']}"))
        overlap = len(query_words & words)
        if overlap:
            scored.append((overlap, record))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [record for _, record in scored[:k]]
