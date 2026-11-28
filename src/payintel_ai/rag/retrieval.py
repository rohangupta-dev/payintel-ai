"""Retrieval: BM25 keyword search, vector (semantic) search, and hybrid fusion with RRF.

Query-time flow:

  question -> BM25 (exact words, e.g. E1045, pacs.008)   -> ranked chunk IDs -+
           -> vector search (meaning, via HNSW in Chroma) -> ranked chunk IDs -+-> RRF -> top-k chunks
"""

import re

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

# Keeps identifiers whole: "pacs.008", "e1045", "camt.056", "1,400" -> tokens.
TOKEN_PATTERN = re.compile(r"[a-z0-9]+(?:\.[0-9]+)?")
RRF_K = 60  # standard constant from the original RRF paper; damps the advantage of rank 1


def tokenize(text: str) -> list[str]:
    """Lowercase and split into words, keeping codes like pacs.008 and E1045 as single tokens."""
    return TOKEN_PATTERN.findall(text.lower())


class BM25Index:
    """Keyword search. A sparse method: scores chunks by shared words, weighting rare words more."""

    def __init__(self, chunks: list[Document]):
        self.ids = [c.metadata["chunk_id"] for c in chunks]
        # Include the section title, so a chunk about "E8100 - Beneficiary bank unreachable" matches "E8100".
        corpus = [tokenize(c.metadata.get("section", "") + " " + c.page_content) for c in chunks]
        self.bm25 = BM25Okapi(corpus)

    def search(self, query: str, k: int = 20) -> list[str]:
        scores = self.bm25.get_scores(tokenize(query))
        ranked = sorted(zip(self.ids, scores), key=lambda pair: pair[1], reverse=True)
        return [chunk_id for chunk_id, score in ranked[:k] if score > 0]


class VectorIndex:
    """Semantic search. A dense method: finds chunks whose embedding is closest to the question's."""

    def __init__(self, vector_store):
        self.store = vector_store

    def search(self, query: str, k: int = 20) -> list[str]:
        results = self.store.similarity_search(query, k=k)
        return [doc.metadata["chunk_id"] for doc in results]


def rrf_fuse(rankings: list[list[str]], k: int = RRF_K) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion: merge ranked lists using positions only, not scores.

    score(chunk) = sum over lists of 1 / (k + rank), rank starting at 1.
    BM25 scores and cosine similarities are on different scales and can't be added,
    but ranks can. A chunk that ranks well in BOTH lists wins.
    """
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda pair: pair[1], reverse=True)


class Retriever:
    """Returns the top-k chunks for a question, using 'bm25', 'vector' or 'hybrid' mode."""

    def __init__(self, chunks: list[Document], bm25: BM25Index, vector, candidates: int = 20):
        self.by_id = {c.metadata["chunk_id"]: c for c in chunks}
        self.bm25 = bm25
        self.vector = vector  # anything with .search(query, k) -> list of chunk IDs
        self.candidates = candidates

    def ranked_ids(self, query: str, mode: str = "hybrid") -> list[str]:
        if mode == "bm25":
            return self.bm25.search(query, self.candidates)
        if mode == "vector":
            return self.vector.search(query, self.candidates)
        if mode == "hybrid":
            fused = rrf_fuse([self.bm25.search(query, self.candidates), self.vector.search(query, self.candidates)])
            return [chunk_id for chunk_id, _ in fused]
        raise ValueError(f"Unknown retrieval mode '{mode}'. Use bm25, vector or hybrid.")

    def retrieve(self, query: str, k: int = 5, mode: str = "hybrid") -> list[Document]:
        return [self.by_id[chunk_id] for chunk_id in self.ranked_ids(query, mode)[:k]]


def load_retriever(chunks_path: str | None = None, chroma_dir: str | None = None) -> Retriever:
    """Load the indexes built by ingest.py. Run ingestion first."""
    from langchain_chroma import Chroma

    from payintel_ai.llm import get_embeddings
    from payintel_ai.rag import ingest

    chunks = ingest.load_chunks(chunks_path or ingest.CHUNKS_PATH)
    store = Chroma(
        collection_name=ingest.COLLECTION,
        embedding_function=get_embeddings(),
        persist_directory=chroma_dir or ingest.CHROMA_DIR,
    )
    return Retriever(chunks, BM25Index(chunks), VectorIndex(store))
