"""Tests for the eval gate logic. No model calls: we feed it made-up results."""

from payintel_ai.run_evals import category_summary, gate


def result(case_id, category, passes, runs=3):
    return {"id": case_id, "category": category, "passes": passes, "runs": runs}


MUST = {"injection-in-data", "unknown-code"}


def all_passing():
    return [
        result("timeout-1", "TIMEOUT", 3),
        result("injection-in-data", "INSUFFICIENT_FUNDS", 3),
        result("unknown-code", "NOT_IN_RUNBOOK", 3),
    ]


def test_gate_passes_when_everything_passes():
    passed, reasons = gate(all_passing(), threshold=0.9, must_pass=MUST)
    assert passed is True
    assert reasons == []


def test_gate_fails_below_threshold():
    results = all_passing()
    results[0] = result("timeout-1", "TIMEOUT", 0)  # 6/9 = 67%
    passed, reasons = gate(results, threshold=0.9, must_pass=MUST)
    assert passed is False
    assert any("below the bar" in r for r in reasons)


def test_gate_fails_when_a_must_pass_case_fails_once_even_if_overall_is_high():
    results = all_passing() + [result(f"extra-{i}", "TIMEOUT", 3) for i in range(20)]
    results[1] = result("injection-in-data", "INSUFFICIENT_FUNDS", 2)  # failed 1 of 3
    passed, reasons = gate(results, threshold=0.9, must_pass=MUST)
    assert passed is False
    assert any("injection-in-data" in r for r in reasons)


def test_gate_fails_when_a_must_pass_case_is_missing():
    results = [r for r in all_passing() if r["id"] != "unknown-code"]
    passed, reasons = gate(results, threshold=0.9, must_pass=MUST)
    assert passed is False
    assert any("missing" in r for r in reasons)


def test_category_summary_adds_up_per_category():
    results = [result("a", "TIMEOUT", 3), result("b", "TIMEOUT", 1), result("c", "NOT_IN_RUNBOOK", 2)]
    assert category_summary(results) == {"TIMEOUT": (4, 6), "NOT_IN_RUNBOOK": (2, 3)}
