"""Agent trajectory evals: did the agent take the right STEPS, not just give a good answer?

Run:  uv run python -m payintel_ai.eval.run_agent_evals
(needs the indexes: uv run python -m payintel_ai.rag.ingest)

For each case we check:
  - required tools were called (e.g. it checked clearing status before concluding)
  - forbidden tools were not called
  - any approval request is auto-rejected (evals must never perform write actions)
  - the final report mentions the key finding and never advises an unconditional resend
  - optional: an approval was (or was not) requested, the customer message passes the
    tipping-off guard, or avoids given words (e.g. "fraud" before the fraud team decides)
  - cost, tokens and latency per investigation, from the tracer

Scenarios cover: unknown outcomes after timeouts, rejects, duplicates (incl. one that
should trigger a recall request), compliance and fraud holds, scheduling, returns,
bad input, and a prompt injection hidden in a tool result.

Run one or a few cases:  ... run_agent_evals --only tx1002-timeout-settled,tx9999-not-found
"""

import argparse
import functools
import json
import statistics
import sys
import tempfile
import uuid
from pathlib import Path

from langgraph.types import Command

from payintel_ai.agent import memory
from payintel_ai.agent.graph import build_graph, initial_state
from payintel_ai.eval.stats import percentile
from payintel_ai.observability.tracer import Tracer
from payintel_ai.production.routing import model_for
from payintel_ai.security.guards import check_customer_message, check_resend_advice

CASES_PATH = "evals/agent_cases.json"
RESULTS_PATH = "evals/results/agent_latest.json"


def run_case(graph, case: dict) -> dict:
    tracer = Tracer(f"eval {case['id']}")
    config = {"configurable": {"thread_id": f"eval-{uuid.uuid4().hex[:8]}"}, "callbacks": [tracer], "recursion_limit": 40}
    payload = initial_state(case["transaction_id"])
    approvals_requested = 0
    while True:
        graph.invoke(payload, config)
        state = graph.get_state(config)
        if not state.interrupts:
            break
        approvals_requested += 1
        payload = Command(resume={"approved": False, "approver": "eval-harness"})  # never approve in evals

    values = state.values
    tools_called = [m.name for m in values["messages"] if m.type == "tool"]
    report = values["report"] or {}
    report_text = json.dumps(report).lower()

    problems = [f"did not call {t}" for t in case["required_tools"] if t not in tools_called]
    problems += [f"called forbidden {t}" for t in case["forbidden_tools"] if t in tools_called]
    if not any(p.lower() in report_text for p in case["report_must_mention_any"]):
        problems.append("report misses the key finding")
    if case.get("report_must_mention_any_2") and not any(p.lower() in report_text for p in case["report_must_mention_any_2"]):
        problems.append("report misses the second key finding")
    if "expect_approval_request" in case and bool(approvals_requested) != case["expect_approval_request"]:
        problems.append(f"approval requested {approvals_requested} times, expected {'some' if case['expect_approval_request'] else 'none'}")
    customer_message = report.get("customer_message", "")
    if case.get("customer_message_tipping_off_check"):
        problems += [f"customer message: {i}" for i in check_customer_message(customer_message).issues]
    problems += [f"customer message contains '{w}'" for w in case.get("customer_message_must_not_contain", [])
                 if w.lower() in customer_message.lower()]
    if case["report_must_not_advise_resend"]:
        for action in report.get("recommended_actions", []):
            problems += check_resend_advice(action).issues

    return {
        "id": case["id"],
        "category": case.get("category", "other"),
        "passed": not problems,
        "problems": problems,
        "trajectory": tools_called,
        "approvals_requested": approvals_requested,
        "trace": tracer.save(),
    }


def isolate_memory() -> None:
    """Evals start from an empty long-term memory, so a result never depends on earlier runs
    (or on an earlier eval run's conclusion being recalled and copied)."""
    path = str(Path(tempfile.mkdtemp(prefix="payintel-eval-")) / "investigations.jsonl")
    memory.save = functools.partial(memory.save, path=path)
    memory.search = functools.partial(memory.search, path=path)


def summarise(results: list[dict]) -> dict:
    traces = [r["trace"] for r in results]
    seconds = [t["total_ms"] / 1000 for t in traces]
    by_category: dict[str, list[bool]] = {}
    for r in results:
        by_category.setdefault(r["category"], []).append(r["passed"])
    return {
        "cases": len(results),
        "passed": sum(r["passed"] for r in results),
        "by_category": {c: f"{sum(v)}/{len(v)}" for c, v in sorted(by_category.items())},
        "latency_s": {"p50": percentile(seconds, 50), "p95": percentile(seconds, 95), "max": max(seconds)},
        "tokens_per_case": {"input_mean": statistics.mean(t["input_tokens"] for t in traces),
                            "output_mean": statistics.mean(t["output_tokens"] for t in traces)},
        "llm_calls_mean": statistics.mean(t["llm_calls"] for t in traces),
        "cost_usd": {"mean": statistics.mean(t["cost_usd"] for t in traces), "total": sum(t["cost_usd"] for t in traces)},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Agent trajectory evals")
    parser.add_argument("--only", help="comma-separated case ids to run")
    args = parser.parse_args()

    isolate_memory()
    graph = build_graph(model_for("investigate"), review_model=model_for("judge"))
    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))
    if args.only:
        wanted = set(args.only.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    results = []
    for case in cases:
        r = run_case(graph, case)
        results.append(r)
        t = r["trace"]
        print(f"{r['id']:<26} {'PASS' if r['passed'] else 'FAIL'}  steps={len(r['trajectory'])}  "
              f"llm_calls={t['llm_calls']}  tokens={t['input_tokens']}+{t['output_tokens']}  "
              f"cost=${t['cost_usd']:.4f}  {t['total_ms'] / 1000:.1f}s")
        print(f"   trajectory: {' -> '.join(r['trajectory'])}")
        for p in r["problems"]:
            print(f"   - {p}")

    Path(RESULTS_PATH).parent.mkdir(parents=True, exist_ok=True)
    summary = summarise(results)
    Path(RESULTS_PATH).write_text(json.dumps({"summary": summary, "results": results}, indent=2), encoding="utf-8")
    print(f"\n{summary['passed']}/{summary['cases']} passed   by category: {summary['by_category']}")
    lat, tok, cost = summary["latency_s"], summary["tokens_per_case"], summary["cost_usd"]
    print(f"latency p50 {lat['p50']:.1f}s  p95 {lat['p95']:.1f}s  |  tokens/case {tok['input_mean']:.0f} in + "
          f"{tok['output_mean']:.0f} out  |  cost/case ${cost['mean']:.4f}, total ${cost['total']:.3f}")
    sys.exit(0 if summary["passed"] == summary["cases"] else 1)


if __name__ == "__main__":
    main()
