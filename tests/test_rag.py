"""Offline tests for the RAG pipeline: no API key, no network.

The vector search is replaced by a stub, so these tests check our chunking,
keyword search, fusion, metrics and prompt building, not the embedding model.
"""

from langchain_core.runnables import RunnableLambda

from payintel_ai.rag.answer import RagAnswer, answer
from payintel_ai.rag.eval_retrieval import hit_at_k, precision_at_k, recall_at_k, reciprocal_rank
from payintel_ai.rag.ingest import chunk_documents, load_documents
from payintel_ai.rag.retrieval import BM25Index, Retriever, rrf_fuse, tokenize


def kb_chunks():
    return chunk_documents(load_documents("data/kb"))


class StubVector:
    """Pretends to be vector search: always returns the same ranking."""

    def __init__(self, ids):
        self.ids = ids

    def search(self, query, k=20):
        return self.ids[:k]


def test_tokenize_keeps_codes_whole():
    tokens = tokenize("Status RJCT on pacs.002 after E1045")
    assert "pacs.002" in tokens and "e1045" in tokens and "rjct" in tokens


def test_every_chunk_has_metadata_and_a_sane_size():
    chunks = kb_chunks()
    assert len(chunks) > 20
    for c in chunks:
        assert c.metadata["source"].endswith(".md")
        assert c.metadata["chunk_id"].startswith("c")
        assert len(c.page_content) <= 800


def test_chunks_do_not_mix_error_codes():
    """Heading-based splitting keeps each error code in its own chunk."""
    for c in kb_chunks():
        if c.metadata["source"] == "error_code_runbook.md" and c.metadata["section"].startswith("E1045"):
            assert "E2050 - Invalid creditor account" not in c.page_content


def test_bm25_finds_exact_error_code():
    chunks = kb_chunks()
    by_id = {c.metadata["chunk_id"]: c for c in chunks}
    top = BM25Index(chunks).search("E8100", k=1)
    assert by_id[top[0]].metadata["section"].startswith("E8100")


def test_rrf_rewards_agreement_between_lists():
    fused = rrf_fuse([["a", "b", "c"], ["c", "a", "d"]])
    order = [chunk_id for chunk_id, _ in fused]
    assert order[0] == "a"           # rank 1 + rank 2
    assert order[1] == "c"           # rank 3 + rank 1
    assert abs(dict(fused)["a"] - (1 / 61 + 1 / 62)) < 1e-12


def test_hybrid_includes_results_only_vector_search_found():
    chunks = kb_chunks()
    vector_only = chunks[-1].metadata["chunk_id"]
    retriever = Retriever(chunks, BM25Index(chunks), StubVector([vector_only]))
    ids = retriever.ranked_ids("zzzqqq", mode="hybrid")
    assert ids == [vector_only]


def test_retrieval_metrics():
    retrieved = ["a.md", "b.md", "c.md"]
    assert hit_at_k(retrieved, ["c.md"], 3) == 1.0
    assert hit_at_k(retrieved, ["c.md"], 2) == 0.0
    assert recall_at_k(retrieved, ["a.md", "z.md"], 3) == 0.5
    assert reciprocal_rank(retrieved, ["b.md"]) == 0.5
    assert reciprocal_rank(retrieved, ["z.md"]) == 0.0


def test_answer_prompt_numbers_and_delimits_sources():
    captured = {}

    class StubModel:
        def with_structured_output(self, schema):
            def respond(prompt_value):
                captured["prompt"] = prompt_value.to_string()
                return RagAnswer(answer="x [1]", cited_sources=[1], in_knowledge_base=True)

            return RunnableLambda(respond)

    chunks = kb_chunks()[:2]
    answer("What is E1045?", chunks, StubModel())
    prompt = captured["prompt"]
    assert '<source n="1"' in prompt and '<source n="2"' in prompt
    assert "ONLY the numbered sources" in prompt
    assert prompt.index("ONLY the numbered sources") < prompt.index("Question: What is E1045?")


def test_precision_at_k_counts_noise_in_top_k():
    retrieved = ["a.md", "b.md", "c.md", "d.md"]
    assert precision_at_k(retrieved, ["a.md", "c.md"], 2) == 0.5   # 1 of top 2 relevant
    assert precision_at_k(retrieved, ["a.md", "c.md"], 4) == 0.5   # 2 of top 4 relevant
    assert precision_at_k(retrieved, ["z.md"], 3) == 0.0
