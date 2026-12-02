"""Benchmark: latency (p50/p95), tokens and cost per task, compared across models.

Run:  uv run python -m payintel_ai.eval.run_benchmark                      # ask + classify, both models
      uv run python -m payintel_ai.eval.run_benchmark --tasks investigate --repeats 1
      uv run python -m payintel_ai.eval.run_benchmark --models gemini-3.6-flash --repeats 3

What it measures, per (task, model):
  - end-to-end latency p50 / p95 / max, plus retrieval time for `ask`
  - input and output tokens per request (output includes reasoning tokens)
  - cost per request and per 1,000 requests, from config/model_prices.json
  - quality signal next to cost, so a cheaper model is never chosen on price alone:
    ask -> share answered in-scope with citations; classify -> accuracy vs expected labels;
    investigate -> trajectory pass rate

The pipelines are called directly, so the semantic cache is NOT involved (cold, worst-case
numbers). Retriever and indexes are loaded before timing starts. Sequential requests only:
this is single-user latency, not a load test.
"""

import argparse
import json
import time
from pathlib import Path

from payintel_ai.eval.stats import describe
from payintel_ai.llm import get_chat_model
from payintel_ai.observability.tracer import Tracer
from payintel_ai.production.routing import DEFAULT_FAST_MODEL, model_name_for

RESULTS_PATH = "evals/results/benchmark_latest.json"
INVESTIGATE_CASES = ["tx1002-timeout-settled", "tx1004-invalid-account", "tx1016-sanctions-hold"]


def traced_model(name: str, tracer: Tracer):
    model = get_chat_model("gemini", model=name)
    model.callbacks = [tracer]  # every call on this model instance is recorded by the tracer
    return model


def bench_ask(model_name: str, repeats: int) -> list[dict]:
    from payintel_ai.rag.answer import answer
    from payintel_ai.rag.rerank import rerank
    from payintel_ai.rag.retrieval import load_retriever

    retriever = load_retriever()
    questions = [c["question"] for c in json.loads(Path("evals/rag_answer_cases.json").read_text()) if c["in_scope"]]
    runs = []
    for _ in range(repeats):
        for q in questions:
            tracer = Tracer(f"bench ask {model_name}")
            model = traced_model(model_name, tracer)
            start = time.perf_counter()
            candidates = retriever.retrieve(q, k=10, mode="hybrid")
            retrieval_ms = (time.perf_counter() - start) * 1000
            result = answer(q, rerank(q, candidates, model, top_n=4), model)
            t = tracer.save()
            runs.append({**t, "retrieval_ms": retrieval_ms, "ok": bool(result.in_knowledge_base and result.cited_sources)})
    return runs


def bench_classify(model_name: str, repeats: int) -> list[dict]:
    from payintel_ai.classifier import classify

    cases = json.loads(Path("evals/classifier_cases.json").read_text())
    runs = []
    for _ in range(repeats):
        for case in cases:
            tracer = Tracer(f"bench classify {model_name}")
            try:
                result = classify(case["transaction"], traced_model(model_name, tracer))
                ok = result.category == case["expected_category"] and result.severity == case.get("expected_severity", result.severity)
            except Exception as error:  # a crash counts as a failed request, the benchmark keeps going
                ok = False
                tracer.spans.append({"type": "error", "error": str(error)[:200], "latency_ms": 0})
            runs.append({**tracer.save(), "ok": ok})
    return runs


def bench_investigate(model_name: str, repeats: int) -> list[dict]:
    from payintel_ai.agent.graph import build_graph
    from payintel_ai.eval.run_agent_evals import CASES_PATH, isolate_memory, run_case

    isolate_memory()
    graph = build_graph(get_chat_model("gemini", model=model_name),
                        review_model=get_chat_model("gemini", model=model_name_for("judge")))
    cases = [c for c in json.loads(Path(CASES_PATH).read_text()) if c["id"] in INVESTIGATE_CASES]
    runs = []
    for _ in range(repeats):
        for case in cases:
            r = run_case(graph, case)
            runs.append({**r["trace"], "ok": r["passed"]})
    return runs


TASKS = {"ask": bench_ask, "classify": bench_classify, "investigate": bench_investigate}


def summarise(runs: list[dict]) -> dict:
    out = {
        "requests": len(runs),
        "quality_ok_rate": sum(r["ok"] for r in runs) / len(runs),
        "latency_s": {k: (v / 1000 if k != "n" else v) for k, v in describe([r["total_ms"] for r in runs]).items()},
        "input_tokens_mean": sum(r["input_tokens"] for r in runs) / len(runs),
        "output_tokens_mean": sum(r["output_tokens"] for r in runs) / len(runs),
        "llm_calls_mean": sum(r["llm_calls"] for r in runs) / len(runs),
        "cost_usd_mean": sum(r["cost_usd"] for r in runs) / len(runs),
        "errors": sum(bool(r["errors"]) for r in runs),
    }
    out["cost_usd_per_1k"] = out["cost_usd_mean"] * 1000
    if "retrieval_ms" in runs[0]:
        out["retrieval_ms"] = describe([r["retrieval_ms"] for r in runs])
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Latency / token / cost benchmark across models")
    parser.add_argument("--tasks", default="ask,classify", help="comma-separated: ask, classify, investigate")
    parser.add_argument("--models", default=f"{model_name_for('answer')},{DEFAULT_FAST_MODEL}")
    parser.add_argument("--repeats", type=int, default=2)
    args = parser.parse_args()

    report = {}
    for task in args.tasks.split(","):
        for model_name in args.models.split(","):
            print(f"running {task} on {model_name} ...", flush=True)
            report.setdefault(task, {})[model_name] = summarise(TASKS[task](model_name, args.repeats))

    print(f"\n{'task':<12}{'model':<24}{'n':>4}{'p50 s':>8}{'p95 s':>8}{'in tok':>8}{'out tok':>9}"
          f"{'$/1k req':>10}{'quality':>9}")
    for task, models in report.items():
        for model_name, s in models.items():
            lat = s["latency_s"]
            print(f"{task:<12}{model_name:<24}{s['requests']:>4}{lat['p50']:>8.2f}{lat['p95']:>8.2f}"
                  f"{s['input_tokens_mean']:>8.0f}{s['output_tokens_mean']:>9.0f}{s['cost_usd_per_1k']:>10.2f}"
                  f"{s['quality_ok_rate']:>9.0%}")

    Path(RESULTS_PATH).parent.mkdir(parents=True, exist_ok=True)
    Path(RESULTS_PATH).write_text(json.dumps({"date": time.strftime("%Y-%m-%d"), "repeats": args.repeats,
                                              "note": "sequential, cold (no semantic cache), single user",
                                              "report": report}, indent=2), encoding="utf-8")
    print(f"\nSaved to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
