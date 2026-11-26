"""Run the classifier eval cases against the REAL model and score them.

Run:  uv run python -m payintel_ai.run_evals
Optional: uv run python -m payintel_ai.run_evals ollama

Unlike the pytest tests (which use a stub), this measures how well the actual
model does. It's the seed of the golden dataset you'll grow until Day 14.
"""

import json
import sys
import time
from pathlib import Path

from payintel_ai.classifier import classify
from payintel_ai.llm import get_chat_model

CASES_PATH = "evals/classifier_cases.json"


def main() -> None:
    provider = sys.argv[1] if len(sys.argv) > 1 else None
    model = get_chat_model(provider)
    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))

    passed = 0
    print(f"{'case':<20} {'expected':<32} {'got':<32} {'secs':>5}  result")
    for case in cases:
        start = time.perf_counter()
        try:
            result = classify(case["transaction"], model)
            got = f"{result.category}/{result.severity}"
        except Exception as error:  # count a crash as a failure, keep going
            got = f"ERROR: {type(error).__name__}"
        seconds = time.perf_counter() - start
        expected = f"{case['expected_category']}/{case['expected_severity']}"
        ok = got == expected
        passed += ok
        print(f"{case['id']:<20} {expected:<32} {got:<32} {seconds:5.1f}  {'PASS' if ok else 'FAIL'}")

    print(f"\nScore: {passed}/{len(cases)} ({passed / len(cases):.0%})")


if __name__ == "__main__":
    main()
