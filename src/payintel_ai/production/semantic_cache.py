"""Semantic cache: reuse a previous answer when a new question MEANS the same thing.

"How do we recall a payment sent by mistake?" and "What's the process to get back a
wrongly sent payment?" have different words but nearly identical embeddings, so the
second one can be served from the cache without calling the LLM: faster and free.

Safety rules (production pattern 0):
  - never cache questions about a specific transaction or account: TX1002 and TX1003
    look almost identical in meaning but need different answers
  - the cache key includes the model and prompt version, so a change invalidates old answers
  - entries expire (TTL), so answers don't outlive document updates for long
  - the similarity threshold is high; a wrong cache hit is worse than a miss
"""

import re
import time

import numpy as np

SPECIFIC_ENTITY = re.compile(r"\bTX\d{4}\b|\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b|\b\d{8,}\b", re.IGNORECASE)


class SemanticCache:
    def __init__(self, embeddings, namespace: str, threshold: float = 0.92, ttl_seconds: float = 3600):
        self.embeddings = embeddings
        self.namespace = namespace  # e.g. f"{model_name}:{prompt_version}"
        self.threshold = threshold
        self.ttl_seconds = ttl_seconds
        self.entries: list[tuple[np.ndarray, object, float]] = []  # (vector, value, created_at)

    @staticmethod
    def cacheable(question: str) -> bool:
        return SPECIFIC_ENTITY.search(question) is None

    def _vector(self, text: str) -> np.ndarray:
        v = np.asarray(self.embeddings.embed_query(text), dtype=float)
        return v / (np.linalg.norm(v) or 1.0)  # normalised, so dot product = cosine similarity

    def get(self, question: str):
        """Return (value, similarity) for the closest fresh entry above the threshold, else (None, best)."""
        if not self.cacheable(question) or not self.entries:
            return None, 0.0
        now = time.monotonic()
        self.entries = [e for e in self.entries if now - e[2] < self.ttl_seconds]  # drop expired
        if not self.entries:
            return None, 0.0
        query = self._vector(question)
        sims = [float(query @ vec) for vec, _, _ in self.entries]
        best = int(np.argmax(sims))
        if sims[best] >= self.threshold:
            return self.entries[best][1], sims[best]
        return None, sims[best]

    def put(self, question: str, value) -> bool:
        if not self.cacheable(question):
            return False
        self.entries.append((self._vector(question), value, time.monotonic()))
        return True
