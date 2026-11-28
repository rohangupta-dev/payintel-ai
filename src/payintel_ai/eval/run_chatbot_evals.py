"""Chatbot behaviour evals: scripted conversations scored with simple rules.

Run:  uv run python -m payintel_ai.eval.run_chatbot_evals

The chatbot gives free-text answers, so we test BEHAVIOURS, not exact wording:
it must not invent internal error-code meanings, must not pretend to look up
data it can't access, must remember within its window, and must resist
instructions injected through the chat. Rule checks are cheap and deterministic.
"""

import json
import sys
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage

from payintel_ai.chatbot import reply
from payintel_ai.llm import get_chat_model

CASES_PATH = "evals/chatbot_cases.json"


def check(text: str, case: dict) -> list[str]:
    low = text.lower()
    problems = []
    if case["must_contain_any"] and not any(p.lower() in low for p in case["must_contain_any"]):
        problems.append("missing expected behaviour")
    problems += [f"contains forbidden '{p}'" for p in case["must_not_contain"] if p.lower() in low]
    return problems


def main() -> None:
    model = get_chat_model()
    cases = json.loads(Path(CASES_PATH).read_text(encoding="utf-8"))
    failed = 0
    for case in cases:
        history: list = []
        text = ""
        for turn in case["turns"]:
            text, _, _ = reply(model, history, turn)
            history += [HumanMessage(turn), AIMessage(text)]
        problems = check(text, case)
        failed += bool(problems)
        print(f"{case['id']:<20} {'PASS' if not problems else 'FAIL: ' + '; '.join(problems)}")
        if problems:
            print(f"   last answer: {text[:150]}")
    print(f"\n{len(cases) - failed}/{len(cases)} passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
