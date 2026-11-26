"""Tests for the classifier that need no API key and no network.

The real LLM is replaced by a stub, so these tests check OUR code: the runbook
lookup, the prompt we build, and the output schema. Whether the real model
classifies well is checked separately by the eval cases in evals/.
"""

import pytest
from langchain_core.runnables import RunnableLambda
from pydantic import ValidationError

from payintel_ai.classifier import (
    ErrorClassification,
    classify,
    classify_transaction,
    find_runbook_section,
)


class StubModel:
    """Pretends to be a chat model. Records the prompt it was sent, returns a fixed answer."""

    def __init__(self):
        self.last_prompt = None

    def with_structured_output(self, schema):
        def answer(prompt_value):
            self.last_prompt = prompt_value.to_string()
            return schema(
                transaction_id="TX1002",
                error_code="E1045",
                category="TIMEOUT",
                severity="HIGH",
                root_cause="No acknowledgement from clearing within 30 seconds.",
                next_steps=["Check clearing status"],
                source="E1045",
            )

        return RunnableLambda(answer)


def test_runbook_section_found():
    section = find_runbook_section("E1045")
    assert "Downstream acknowledgement timeout" in section
    assert "E2050" not in section  # only the one section, not the whole runbook


def test_runbook_section_missing_code():
    assert find_runbook_section("E9999") == ""
    assert find_runbook_section("") == ""


def test_prompt_contains_delimited_source_and_transaction():
    model = StubModel()
    classify_transaction("TX1002", model)
    prompt = model.last_prompt
    assert "<runbook>" in prompt and "</runbook>" in prompt
    assert "<transaction>" in prompt and "</transaction>" in prompt
    assert "Downstream acknowledgement timeout" in prompt  # source supplied in context
    assert "TX1002" in prompt


def test_static_instructions_come_before_changing_data():
    """Prompt caching needs the fixed part first."""
    model = StubModel()
    classify_transaction("TX1002", model)
    prompt = model.last_prompt
    assert prompt.index("payment operations analyst") < prompt.index("<transaction>")


def test_unknown_code_sends_empty_runbook_section():
    model = StubModel()
    classify({"transaction_id": "TX9999", "error_code": "E9999"}, model)
    assert "<runbook>\n\n</runbook>" in model.last_prompt


def test_unknown_transaction_raises():
    with pytest.raises(ValueError):
        classify_transaction("TX0000", StubModel())


def test_schema_rejects_invented_severity():
    """The enum stops the model inventing values that downstream code can't handle."""
    with pytest.raises(ValidationError):
        ErrorClassification(
            transaction_id="TX1002",
            error_code="E1045",
            category="TIMEOUT",
            severity="CRITICAL",  # not LOW/MEDIUM/HIGH
            root_cause="x",
            next_steps=[],
            source="E1045",
        )
