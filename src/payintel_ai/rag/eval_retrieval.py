"""Retrieval evaluation: compare BM25, vector and hybrid search on the same questions.

Run:  uv run python -m payintel_ai.rag.eval_retrieval

No LLM generation is involved, only retrieval (plus one embedding call per question),
so it's fast and nearly free. It answers: "does the right document reach the LLM?"
Most RAG failures in production are retrieval failures, so this is measured first.

Metrics (per question, then averaged):
  Hit@k     - 1 if ANY relevant source is in the top k, else 0
  Precision@k - share of the top k results that are relevant (noise in the context)
  Recall@k  - share of the relevant sources found in the top k (missing evidence)
  MRR       - 1 / rank of the first relevant result (1.0 = first, 0.5 = second, ...)

Precision and recall pull against each other: a bigger k finds more evidence
(recall up) but adds more noise (precision down). Note: most questions here have
only 1-2 relevant documents, so Precision@3 has a ceiling of 33-67%.

Each case has a `type` (direct, paraphrase, exact-code, multi-doc, original) so results
can be broken down: BM25 should win on exact codes, vectors on paraphrases.
"""

import json
from datetime import date
from pathlib import Path

CASES_PATH = "evals/retrieval_cases.json"
RESULTS_PATH = "evals/results/retrieval_latest.json"
MODES = ["bm25", "vector", "hybrid"]
K = 5


def sources_in_order(chunks) -> list[str]:
    """Source files of the retrieved chunks, in rank order, without repeats."""
    seen: list[str] = []
    for c in chunks:
        if c.metadata["source"] not in seen:
            seen.append(c.metadata["source"])
    return seen


def hit_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    return 1.0 if set(retrieved[:k]) & set(relevant) else 0.0


def precision_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    return len(set(retrieved[:k]) & set(relevant)) / k if k else 0.0


def recall_at_k(retrieved: list[str], relevant: list[str], k: int) -> float:
    return len(set(retrieved[:k]) & set(relevant)) / len(relevant) if relevant else 0.0


def reciprocal_rank(retrieved: list[str], relevant: list[str]) -> float:
    for rank, source in enumerate(retrieved, start=1):
        if source in relevant:
            return 1.0 / rank
    return 0.0


def evaluate(retriever, cases: list[dict], k: int = K) -> dict:
    """Return average metrics per mode, plus the per-question first-relevant rank."""
    report: dict = {}
    for mode in MODES:
        hits, precisions, recalls, rrs, per_case, by_type = [], [], [], [], {}, {}
        for case in cases:
            # Retrieve extra chunks: several chunks can come from the same file.
            retrieved = sources_in_order(retriever.retrieve(case["question"], k=k * 3, mode=mode))
            rr = reciprocal_rank(retrieved, case["relevant_sources"])
            hits.append(hit_at_k(retrieved, case["relevant_sources"], 3))
            precisions.append(precision_at_k(retrieved, case["relevant_sources"], 3))
            recalls.append(recall_at_k(retrieved, case["relevant_sources"], k))
            rrs.append(rr)
            per_case[case["id"]] = round(1 / rr) if rr else None  # rank of first relevant source
            by_type.setdefault(case.get("type", "other"), []).append(hits[-1])
        n = len(cases)
        report[mode] = {
            "hit@3": sum(hits) / n,
            "precision@3": sum(precisions) / n,
            f"recall@{k}": sum(recalls) / n,
            "mrr": sum(rrs) / n,
            "hit@3_by_type": {t: sum(v) / len(v) for t, v in sorted(by_type.items())},
            "first_relevant_rank": per_case,
        }
    return report


def main() -> None:
    from payintel_ai.rag.retrieval import load_retriever

    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))
    report = evaluate(load_retriever(), cases)

    n_docs = len(list(Path("data/kb").glob("*.md")))
    print(f"{len(cases)} questions over {n_docs} documents, relevance judged by source document\n")
    print(f"{'mode':<8} {'Hit@3':>7} {'Prec@3':>7} {'Recall@' + str(K):>9} {'MRR':>6}")
    for mode in MODES:
        m = report[mode]
        print(f"{mode:<8} {m['hit@3']:>7.0%} {m['precision@3']:>7.0%} {m[f'recall@{K}']:>9.0%} {m['mrr']:>6.2f}")

    types = sorted(report[MODES[0]]["hit@3_by_type"])
    counts = {t: sum(c.get("type", "other") == t for c in cases) for t in types}
    print(f"\nHit@3 by question type\n{'type':<14}{'n':>4}" + "".join(f"{mode:>8}" for mode in MODES))
    for t in types:
        print(f"{t:<14}{counts[t]:>4}" + "".join(f"{report[mode]['hit@3_by_type'][t]:>8.0%}" for mode in MODES))

    print("\nRank of the first relevant source per question (- = not found):")
    print(f"{'question':<28}" + "".join(f"{mode:>8}" for mode in MODES))
    for case in cases:
        ranks = [report[mode]["first_relevant_rank"][case["id"]] for mode in MODES]
        print(f"{case['id']:<28}" + "".join(f"{(r if r else '-'):>8}" for r in ranks))

    Path(RESULTS_PATH).parent.mkdir(parents=True, exist_ok=True)
    Path(RESULTS_PATH).write_text(
        json.dumps({"date": date.today().isoformat(), "k": K, "n_questions": len(cases), "n_documents": n_docs, "report": report}, indent=2), encoding="utf-8"
    )
    print(f"\nSaved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
