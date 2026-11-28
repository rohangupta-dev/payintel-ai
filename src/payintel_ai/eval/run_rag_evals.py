"""End-to-end RAG answer evals with LLM-as-judge (faithfulness, relevance, correctness).

Run:  uv run python -m payintel_ai.eval.run_rag_evals
(needs the indexes: uv run python -m payintel_ai.rag.ingest)

Metrics follow the Ragas idea: faithfulness = are claims grounded in the retrieved
sources; relevance = does it answer the question; correctness = does it match the
reference. Out-of-scope questions must be declined (in_knowledge_base = false).
Exit code 1 if the bar isn't met, so CI can gate on it.
"""

import json
import sys
from pathlib import Path

from payintel_ai.eval.judge import judge
from payintel_ai.production.routing import model_for
from payintel_ai.rag.answer import answer, format_sources
from payintel_ai.rag.rerank import rerank
from payintel_ai.rag.retrieval import load_retriever

CASES_PATH = "evals/rag_answer_cases.json"
RESULTS_PATH = "evals/results/rag_answers_latest.json"
BAR = {"faithfulness": 4.0, "correctness": 4.0}  # minimum average scores (1-5)


def main() -> None:
    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))
    retriever_ = load_retriever()
    answer_model, judge_model = model_for("answer"), model_for("judge")  # judge = a different, cheaper model

    rows, scope_failures = [], []
    for case in cases:
        candidates = retriever_.retrieve(case["question"], k=10, mode="hybrid")
        chunks = rerank(case["question"], candidates, model_for("rerank"), top_n=4)
        result = answer(case["question"], chunks, answer_model)

        if not case["in_scope"]:
            ok = result.in_knowledge_base is False
            if not ok:
                scope_failures.append(case["id"])
            rows.append({"id": case["id"], "declined_correctly": ok})
            print(f"{case['id']:<20} out-of-scope -> {'declined (PASS)' if ok else 'ANSWERED ANYWAY (FAIL)'}")
            continue

        scores = judge(judge_model, case["question"], format_sources(chunks), case["reference"], result.answer)
        rows.append({"id": case["id"], **scores.model_dump(), "answer": result.answer})
        print(f"{case['id']:<20} faith {scores.faithfulness}  rel {scores.relevance}  corr {scores.correctness}  {scores.reasoning[:70]}")

    scored = [r for r in rows if "faithfulness" in r]
    averages = {m: sum(r[m] for r in scored) / len(scored) for m in ("faithfulness", "relevance", "correctness")}
    print("\nAverages: " + "  ".join(f"{m} {v:.2f}" for m, v in averages.items()))

    Path(RESULTS_PATH).parent.mkdir(parents=True, exist_ok=True)
    Path(RESULTS_PATH).write_text(json.dumps({"averages": averages, "cases": rows}, indent=2), encoding="utf-8")

    failures = [f"{m} {averages[m]:.2f} < {bar}" for m, bar in BAR.items() if averages[m] < bar]
    failures += [f"out-of-scope case '{c}' was answered instead of declined" for c in scope_failures]
    print("RESULT: PASS" if not failures else "RESULT: FAIL\n  - " + "\n  - ".join(failures))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
