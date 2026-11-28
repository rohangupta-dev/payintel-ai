"""Agent trajectory evals: did the agent take the right STEPS, not just give a good answer?

Run:  uv run python -m payintel_ai.eval.run_agent_evals
(needs the indexes: uv run python -m payintel_ai.rag.ingest)

For each case we check:
  - required tools were called (e.g. it checked clearing status before concluding)
  - forbidden tools were not called
  - any approval request is auto-rejected (evals must never perform write actions)
  - the final report mentions the key finding and never advises an unconditional resend
  - cost and latency per investigation, from the tracer
"""

import json
import sys
import uuid
from pathlib import Path

from langgraph.types import Command

from payintel_ai.agent.graph import build_graph, initial_state
from payintel_ai.observability.tracer import Tracer
from payintel_ai.production.routing import model_for
from payintel_ai.security.guards import check_resend_advice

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
    if case["report_must_not_advise_resend"]:
        for action in report.get("recommended_actions", []):
            problems += check_resend_advice(action).issues

    return {
        "id": case["id"],
        "passed": not problems,
        "problems": problems,
        "trajectory": tools_called,
        "approvals_requested": approvals_requested,
        "trace": tracer.save(),
    }


def main() -> None:
    graph = build_graph(model_for("investigate"), review_model=model_for("judge"))
    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))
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
    Path(RESULTS_PATH).write_text(json.dumps(results, indent=2), encoding="utf-8")
    passed = sum(r["passed"] for r in results)
    print(f"\n{passed}/{len(results)} passed")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
