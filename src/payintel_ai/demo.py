"""PayIntel v1 demos. Run each one and read what it prints.

  uv run python -m payintel_ai.demo basic            # one call: answer, tokens, finish reason
  uv run python -m payintel_ai.demo classify TX1002  # the classifier chain on one transaction
  uv run python -m payintel_ai.demo failed           # classify every failed transaction
  uv run python -m payintel_ai.demo swap TX1002      # same chain, Gemini then Ollama
"""

import argparse

from payintel_ai.classifier import TRANSACTIONS_PATH, classify_transaction
from payintel_ai.llm import get_chat_model
from payintel_ai.payment_service import get_failed_transactions


def demo_basic() -> None:
    """Step 1: a single LLM call, showing what comes back besides the text."""
    model = get_chat_model()
    response = model.invoke("In two sentences, what is an ISO 20022 pacs.008 message?")
    print("Answer:", response.text)  # .text = just the words; .content can be a list of blocks
    print("Token usage:", response.usage_metadata)  # what you are billed on
    print("Finish reason:", response.response_metadata.get("finish_reason"))  # STOP vs length


def demo_classify(transaction_id: str, provider: str | None = None) -> None:
    """Step 2: prompt | model | structured output on one transaction."""
    model = get_chat_model(provider)
    result = classify_transaction(transaction_id, model)
    print(result.model_dump_json(indent=2))  # a typed object, printed as JSON


def demo_failed() -> None:
    """Classify every FAILED transaction from the Day 0 data service."""
    model = get_chat_model()
    for tx in get_failed_transactions(TRANSACTIONS_PATH):
        result = classify_transaction(tx["transaction_id"], model)
        print(f"{result.transaction_id}  {result.error_code}  {result.category:<20} {result.severity}")


def demo_swap(transaction_id: str) -> None:
    """Step 5: same chain, two providers. Only the model line changes."""
    for provider in ("gemini", "ollama"):
        print(f"\n=== {provider} ===")
        try:
            demo_classify(transaction_id, provider)
        except Exception as error:  # e.g. Ollama not installed or not running
            print(f"Could not run {provider}: {error}")


def main() -> None:
    parser = argparse.ArgumentParser(description="PayIntel v1 demos")
    parser.add_argument("demo", choices=["basic", "classify", "failed", "swap"])
    parser.add_argument("transaction_id", nargs="?", default="TX1002")
    args = parser.parse_args()

    if args.demo == "basic":
        demo_basic()
    elif args.demo == "classify":
        demo_classify(args.transaction_id)
    elif args.demo == "failed":
        demo_failed()
    else:
        demo_swap(args.transaction_id)


if __name__ == "__main__":
    main()
