"""PayIntel v1 chatbot: a terminal chat with history and streaming.

Run:  uv run python -m payintel_ai.chatbot
Type 'exit' to quit.

What to notice while chatting:
- The API is stateless: this code resends the recent history on every turn.
- The input-token count printed after each answer grows as the chat gets longer,
  until the sliding window (MAX_TURNS) caps it.
- Streaming: words appear as they are generated (decode), after a short pause (prefill).
"""

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from payintel_ai.llm import get_chat_model

MAX_TURNS = 3  # sliding window: keep only the last 3 question/answer pairs

SYSTEM_PROMPT = (
    "You are PayIntel, a helpful assistant for a payment operations team at a "
    "Norwegian bank. Answer briefly and clearly. If you are not sure, say so. "
    "You do not have access to the bank's internal systems or runbooks yet, so "
    "never invent internal error code meanings."
)


def trim_history(history: list, max_turns: int = MAX_TURNS) -> list:
    """Keep only the last max_turns pairs (each turn = 1 human + 1 AI message)."""
    return history[-2 * max_turns :]


def reply(model, history: list, question: str, stream: bool = False):
    """One chat turn: send system prompt + recent history + question.

    Returns (answer text, token usage, number of messages sent)."""
    messages = [SystemMessage(SYSTEM_PROMPT), *trim_history(history), HumanMessage(question)]
    full = None
    for chunk in model.stream(messages):  # streaming: pieces arrive as they are generated
        if stream:
            print(chunk.text, end="", flush=True)  # .text skips reasoning signatures
        full = chunk if full is None else full + chunk  # chunks add up to one message
    text = full.text if full else ""
    return text, (getattr(full, "usage_metadata", None) or {}), len(messages)


def main() -> None:
    model = get_chat_model(temperature=0.3)
    history: list = []
    print("PayIntel chat. Type 'exit' to quit.\n")

    while True:
        question = input("You: ").strip()
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue

        print("PayIntel: ", end="", flush=True)
        text, usage, sent = reply(model, history, question, stream=True)
        print()
        print(
            f"   [sent {sent} messages | input tokens: {usage.get('input_tokens', '?')}"
            f" | output tokens: {usage.get('output_tokens', '?')}]\n"
        )

        history += [HumanMessage(question), AIMessage(text)]


if __name__ == "__main__":
    main()
