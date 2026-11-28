"""Run an investigation from the terminal, with human approval when the agent asks.

Run:  uv run python -m payintel_ai.agent.run TX1002
      uv run python -m payintel_ai.agent.run TX1006
      uv run python -m payintel_ai.agent.run TX1004 --auto-reject   # reject any approval request

You'll see each tool call as it happens, any approval request, then the final report
and the trace summary (LLM calls, tokens, cost, latency).
"""

import argparse
import json
import uuid

from langgraph.types import Command

from payintel_ai.agent.graph import build_graph, initial_state
from payintel_ai.llm import get_chat_model
from payintel_ai.observability.tracer import Tracer


def print_events(chunk: dict) -> None:
    """Show what each node did: tool calls requested, tool results received."""
    for node, update in chunk.items():
        if node == "__interrupt__" or not isinstance(update, dict):
            continue
        for message in update.get("messages", []):
            for call in getattr(message, "tool_calls", []) or []:
                print(f"  -> {call['name']}({json.dumps(call['args'])})")
            if message.type == "tool":
                print(f"     <- {message.name}: {str(message.content)[:120].replace(chr(10), ' ')}...")
        if node in {"write_report", "compliance_review"}:
            print(f"  [{node}]")


def investigate(transaction_id: str, auto_reject: bool = False) -> dict:
    graph = build_graph(get_chat_model())
    tracer = Tracer(name=f"investigate {transaction_id}")
    config = {"configurable": {"thread_id": f"{transaction_id}-{uuid.uuid4().hex[:6]}"}, "callbacks": [tracer], "recursion_limit": 40}

    print(f"Investigating {transaction_id}...")
    payload = initial_state(transaction_id)
    while True:
        for chunk in graph.stream(payload, config, stream_mode="updates"):
            print_events(chunk)
        state = graph.get_state(config)
        if not state.interrupts:
            break
        # The graph is paused at a human-in-the-loop checkpoint.
        request = state.interrupts[0].value
        print(f"\nAPPROVAL NEEDED: {request['action']} for {request['transaction_id']}\n  reason: {request['reason']}")
        approved = False if auto_reject else input("  Approve? [y/N] ").strip().lower() == "y"
        payload = Command(resume={"approved": approved, "approver": "operator"})  # resume from the checkpoint

    report = graph.get_state(config).values["report"]
    review = graph.get_state(config).values["review"]
    print("\n=== Investigation report ===")
    print(json.dumps(report, indent=2))
    print(f"\nCompliance review: {'APPROVED' if review['approved'] else 'ISSUES: ' + '; '.join(review['issues'])}")
    print(f"Trace: {json.dumps(tracer.save())}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="PayIntel investigation agent")
    parser.add_argument("transaction_id")
    parser.add_argument("--auto-reject", action="store_true", help="reject approval requests without asking")
    args = parser.parse_args()
    investigate(args.transaction_id.upper(), args.auto_reject)


if __name__ == "__main__":
    main()
