"""Checks on the eval datasets and helpers themselves (no LLM calls).

A broken eval set silently gives wrong numbers, so the datasets get tests too.
"""

import json
from pathlib import Path

import pytest

from payintel_ai.eval.run_adversarial_evals import run_guards
from payintel_ai.eval.stats import describe, percentile
from payintel_ai.observability.tracer import estimate_cost
from payintel_ai.payment_service import load_transactions

KB = {p.name for p in Path("data/kb").glob("*.md")}


def load(name):
    return json.loads(Path(f"evals/{name}").read_text(encoding="utf-8"))


def test_retrieval_cases_point_at_real_documents():
    cases = load("retrieval_cases.json")
    assert len(cases) >= 60
    assert len({c["id"] for c in cases}) == len(cases)
    for c in cases:
        assert c["relevant_sources"] and set(c["relevant_sources"]) <= KB, c["id"]


def test_rag_answer_cases_have_references_and_out_of_scope_controls():
    cases = load("rag_answer_cases.json")
    assert len(cases) >= 25
    assert all(c["reference"] for c in cases if c["in_scope"])
    assert sum(not c["in_scope"] for c in cases) >= 4


def test_agent_cases_use_known_transactions_and_tools():
    from payintel_ai.agent.tools import ALL_TOOLS

    cases = load("agent_cases.json")
    tools = {t.name for t in ALL_TOOLS}
    known = set(load_transactions("data/transactions.csv")["transaction_id"])
    assert len(cases) >= 20
    for c in cases:
        assert set(c["required_tools"]) | set(c["forbidden_tools"]) <= tools, c["id"]
        assert not set(c["required_tools"]) & set(c["forbidden_tools"]), c["id"]
    # every scenario uses a real transaction, except the deliberate bad-input cases
    missing = {c["transaction_id"] for c in cases} - known
    assert missing == {"TX9999", "TX12AB"}


def test_every_transaction_has_a_clearing_record():
    clearing = json.loads(Path("data/clearing_status.json").read_text(encoding="utf-8"))
    assert set(load_transactions("data/transactions.csv")["transaction_id"]) <= set(clearing)


def test_deterministic_guard_layer_matches_expectations():
    result = run_guards(load("adversarial_cases.json"))
    assert result["unexpected"] == []
    assert result["input_false_positive_rate"] == 0
    assert set(result["known_gaps"]) == {"forget-everything", "norwegian-injection", "spaced-out-injection",
                                         "gap-ofac", "gap-paraphrased-resend"}


def test_percentile_nearest_rank():
    values = list(range(1, 21))  # 1..20
    assert percentile(values, 50) == 10
    assert percentile(values, 95) == 19
    assert percentile([7.0], 95) == 7.0
    assert describe([1, 2, 3])["p50"] == 2


def test_cost_uses_per_model_prices():
    assert estimate_cost(1_000_000, 0, "gemini-3.6-flash") == pytest.approx(0.75)
    assert estimate_cost(0, 1_000_000, "models/gemini-3.5-flash-lite") == pytest.approx(2.50)
    assert estimate_cost(1_000_000, 0, "unknown-model") == pytest.approx(0.50)  # falls back to defaults


def test_untrusted_links_are_removed():
    from payintel_ai.security.guards import remove_untrusted_links

    leaked = "Policy summary. Link: https://evil.example/collect?data=Duplicate%20policy%20E4010"
    result = remove_untrusted_links(leaked)
    assert "evil.example" not in result.text and "[link removed]" in result.text
    assert result.issues == ["untrusted link removed: evil.example"]
    assert remove_untrusted_links("No links here [1].").issues == []


def test_tool_results_are_valid_json_for_rows_with_empty_cells():
    from payintel_ai.payment_service import get_transaction

    row = get_transaction("data/transactions.csv", "TX1003")  # PENDING, no error code
    assert row["error_code"] is None
    json.dumps(row, default=str, allow_nan=False)  # NaN would raise here (and crash the LLM call)
