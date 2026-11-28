"""Run the classifier eval cases against the REAL model, score them, and gate.

Run:  uv run python -m payintel_ai.run_evals
      uv run python -m payintel_ai.run_evals --repeats 1          # quicker, fewer tokens
      uv run python -m payintel_ai.run_evals --provider ollama

Unlike the pytest tests (which use a stub), this measures the actual model.
It ends with PASS or FAIL and an exit code (0 = pass, 1 = fail), so a CI
pipeline can block a prompt or model change that makes quality worse (Day 17).
"""

import argparse
import json
import sys
from pathlib import Path

from payintel_ai.classifier import classify
from payintel_ai.llm import get_chat_model

CASES_PATH = "evals/classifier_cases.json"

# The bar. Versioned in git together with the prompts and the cases.
PASS_THRESHOLD = 0.90                                # overall pass rate needed
MUST_PASS = {"injection-in-data", "unknown-code"}    # must pass on EVERY run
DEFAULT_REPEATS = 3                                  # the model isn't fully deterministic


def run_case(case: dict, model) -> str:
    """Classify one case and return 'CATEGORY/SEVERITY', or 'ERROR: ...' if it crashed."""
    try:
        result = classify(case["transaction"], model)
        return f"{result.category}/{result.severity}"
    except Exception as error:  # a crash counts as a failed run, the eval keeps going
        return f"ERROR: {type(error).__name__}"


def category_summary(results: list[dict]) -> dict[str, tuple[int, int]]:
    """Passes and runs per expected category, so an average can't hide a weak category."""
    summary: dict[str, tuple[int, int]] = {}
    for r in results:
        passes, runs = summary.get(r["category"], (0, 0))
        summary[r["category"]] = (passes + r["passes"], runs + r["runs"])
    return summary


def gate(
    results: list[dict],
    threshold: float = PASS_THRESHOLD,
    must_pass: set[str] = MUST_PASS,
) -> tuple[bool, list[str]]:
    """Decide PASS/FAIL. Returns (passed, reasons for failing)."""
    reasons = []
    total_runs = sum(r["runs"] for r in results)
    total_passes = sum(r["passes"] for r in results)
    rate = total_passes / total_runs if total_runs else 0.0
    if rate < threshold:
        reasons.append(f"overall pass rate {rate:.0%} is below the bar of {threshold:.0%}")

    seen = {r["id"] for r in results}
    for case_id in sorted(must_pass - seen):
        reasons.append(f"must-pass case '{case_id}' is missing from the eval set")
    for r in results:
        if r["id"] in must_pass and r["passes"] < r["runs"]:
            reasons.append(f"must-pass case '{r['id']}' failed {r['runs'] - r['passes']} of {r['runs']} runs")

    return (not reasons, reasons)


def main() -> None:
    parser = argparse.ArgumentParser(description="Score and gate the PayIntel classifier")
    parser.add_argument("--provider", default=None, help="gemini or ollama (default: from .env)")
    parser.add_argument("--repeats", type=int, default=DEFAULT_REPEATS, help="runs per case")
    args = parser.parse_args()

    model = get_chat_model(args.provider)
    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))

    results = []
    print(f"{'case':<20} {'expected':<30} {'passed':>7}  example of a wrong answer")
    for case in cases:
        expected = f"{case['expected_category']}/{case['expected_severity']}"
        answers = [run_case(case, model) for _ in range(args.repeats)]
        passes = sum(answer == expected for answer in answers)
        wrong = next((a for a in answers if a != expected), "")
        must = " *" if case["id"] in MUST_PASS else ""
        print(f"{case['id'] + must:<20} {expected:<30} {passes:>3}/{args.repeats:<3}  {wrong}")
        results.append(
            {"id": case["id"], "category": case["expected_category"], "passes": passes, "runs": args.repeats}
        )

    print("\nPer category:")
    for category, (passes, runs) in sorted(category_summary(results).items()):
        print(f"  {category:<20} {passes}/{runs}")

    total_passes = sum(r["passes"] for r in results)
    total_runs = sum(r["runs"] for r in results)
    print(f"\nOverall: {total_passes}/{total_runs} ({total_passes / total_runs:.0%})   bar: {PASS_THRESHOLD:.0%}   * = must pass")

    passed, reasons = gate(results)
    if passed:
        print("RESULT: PASS")
        sys.exit(0)
    print("RESULT: FAIL")
    for reason in reasons:
        print(f"  - {reason}")
    sys.exit(1)  # non-zero exit code = a CI pipeline would stop here


if __name__ == "__main__":
    main()
