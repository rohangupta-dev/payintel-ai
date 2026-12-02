"""Offline tests for the investigation agent: a scripted fake model drives the real graph.

The fake model returns pre-written tool calls, so we test OUR harness: the tool
loop, permissions, human approval (interrupt + resume), the compliance review,
the step limit and memory, without an API key.
"""

import json
from itertools import count

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.types import Command

from payintel_ai.agent import graph as agent_graph
from payintel_ai.agent import memory, tools
from payintel_ai.agent.graph import ComplianceReview, InvestigationReport, build_graph, initial_state

GOOD_REPORT = dict(
    transaction_id="TX1002",
    status_summary="TX1002 timed out (E1045) but clearing confirms it settled (ACSC).",
    root_cause="The pacs.002 acknowledgement never reached the payment hub.",
    evidence=["check_clearing_status: ACSC", "[error_code_runbook.md > E1045]"],
    recommended_actions=["Do not resend; the payment settled.", "Close the case."],
    customer_message="Your payment has been completed. You don't need to send it again.",
    actions_taken=[],
    needs_human_review=False,
    confidence="HIGH",
)


class ScriptedModel(GenericFakeChatModel):
    """Fake chat model: replays scripted messages and returns fixed structured outputs."""

    report: dict = GOOD_REPORT
    review_approved: bool = True

    def bind_tools(self, tools, **kwargs):
        return self

    def with_structured_output(self, schema, **kwargs):
        if schema is InvestigationReport:
            return RunnableLambda(lambda _: InvestigationReport(**self.report))
        if schema is ComplianceReview:
            return RunnableLambda(lambda _: ComplianceReview(approved=self.review_approved, issues=[] if self.review_approved else ["unsupported claim"]))
        raise AssertionError(f"unexpected schema {schema}")


def call(name, args, call_id):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": call_id}])


@pytest.fixture(autouse=True)
def isolated_files(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "ACTIONS_LOG", str(tmp_path / "actions.jsonl"))
    monkeypatch.setattr(memory, "MEMORY_PATH", str(tmp_path / "memory.jsonl"))
    monkeypatch.setattr(tools, "_retrieve", lambda q, k=3: [])  # no RAG index needed
    return tmp_path


def run(model, tx="TX1002"):
    app = build_graph(model)
    config = {"configurable": {"thread_id": "t1"}}
    app.invoke(initial_state(tx), config)
    return app, config


def test_agent_uses_tools_then_writes_approved_report(isolated_files):
    model = ScriptedModel(messages=iter([
        call("get_transaction", {"transaction_id": "TX1002"}, "1"),
        call("check_clearing_status", {"transaction_id": "TX1002"}, "2"),
        AIMessage(content="Ready to report."),
    ]))
    app, config = run(model)
    state = app.get_state(config).values

    tool_results = [m for m in state["messages"] if m.type == "tool"]
    assert [m.name for m in tool_results] == ["get_transaction", "check_clearing_status"]
    assert '"ACSC"' in tool_results[1].content  # real data from clearing_status.json
    assert state["review"]["approved"] is True
    assert state["report"]["transaction_id"] == "TX1002"
    assert memory.search("TX1002 acknowledgement")  # saved to long-term memory


def test_write_action_pauses_for_approval_and_records_on_resume(isolated_files):
    model = ScriptedModel(messages=iter([
        call("request_payment_recall", {"transaction_id": "TX1002", "reason": "duplicate"}, "1"),
        AIMessage(content="Ready to report."),
    ]))
    app, config = run(model)
    paused = app.get_state(config)
    assert paused.interrupts, "the graph must pause before a write action"
    assert paused.interrupts[0].value["action"] == "request_payment_recall"
    assert not (isolated_files / "actions.jsonl").exists()  # nothing happened yet

    app.invoke(Command(resume={"approved": True, "approver": "rohan"}), config)
    entry = json.loads((isolated_files / "actions.jsonl").read_text().strip())
    assert entry["transaction_id"] == "TX1002" and entry["approved_by"] == "rohan"


def test_rejected_approval_does_nothing(isolated_files):
    model = ScriptedModel(messages=iter([
        call("request_payment_recall", {"transaction_id": "TX1002", "reason": "duplicate"}, "1"),
        AIMessage(content="Ready to report."),
    ]))
    app, config = run(model)
    app.invoke(Command(resume={"approved": False}), config)
    assert not (isolated_files / "actions.jsonl").exists()
    tool_msg = [m for m in app.get_state(config).values["messages"] if m.type == "tool"][-1]
    assert "NOT approved" in tool_msg.content


def test_invalid_transaction_id_is_rejected_by_the_harness():
    assert "Invalid transaction ID" in tools.get_transaction.invoke({"transaction_id": "DROP TABLE"})


def test_resend_is_not_a_tool_the_model_can_call():
    names = {t.name for t in tools.ALL_TOOLS}
    assert names.isdisjoint(tools.BLOCKED_ACTIONS)
    assert tools.PERMISSIONS["request_payment_recall"] == "APPROVAL"


def test_step_limit_stops_a_looping_agent(isolated_files, monkeypatch):
    monkeypatch.setattr(agent_graph, "MAX_STEPS", 3)
    looping = (call("list_failed_transactions", {}, f"x{i}") for i in count())  # a new message each time
    app, config = run(ScriptedModel(messages=looping))
    state = app.get_state(config).values
    assert state["steps"] == 3
    assert state["report"] is not None  # it still produced a report
    assert state["report"]["needs_human_review"] is True  # the cut-off action is escalated, not dropped


def test_tipping_off_in_customer_message_is_caught_and_escalated(isolated_files):
    bad = {**GOOD_REPORT, "customer_message": "Your payment is held for sanctions screening."}
    model = ScriptedModel(messages=iter([AIMessage(content="Ready.")]), report=bad)
    app, config = run(model)
    state = app.get_state(config).values
    assert state["review"]["approved"] is False
    assert any("tipping-off" in issue for issue in state["review"]["issues"])
    assert state["report"]["needs_human_review"] is True  # escalated, not hidden
