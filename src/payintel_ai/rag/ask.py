"""Ask the knowledge base a question: retrieve -> (rerank) -> answer with citations.

Run:  uv run python -m payintel_ai.rag.ask "Can we resend a payment that failed with E1045?"
      uv run python -m payintel_ai.rag.ask "..." --mode bm25          # keyword only
      uv run python -m payintel_ai.rag.ask "..." --mode vector        # semantic only
      uv run python -m payintel_ai.rag.ask "..." --no-rerank
      uv run python -m payintel_ai.rag.ask                            # interactive
"""

import argparse

from payintel_ai.llm import get_chat_model
from payintel_ai.rag.answer import answer
from payintel_ai.rag.rerank import rerank
from payintel_ai.rag.retrieval import load_retriever

CANDIDATES = 10  # retrieved before reranking
TOP_N = 4        # sent to the LLM


def ask_once(question: str, retriever, model, mode: str, use_rerank: bool) -> None:
    candidates = retriever.retrieve(question, k=CANDIDATES, mode=mode)
    chunks = rerank(question, candidates, model, top_n=TOP_N) if use_rerank else candidates[:TOP_N]

    print(f"\nRetrieved ({mode}{', reranked' if use_rerank else ''}):")
    for i, c in enumerate(chunks, start=1):
        print(f"  [{i}] {c.metadata['source']} > {c.metadata.get('section', '')}")

    result = answer(question, chunks, model)
    print(f"\nAnswer:\n{result.answer}")
    if not result.in_knowledge_base:
        print("\n(Not covered by the knowledge base.)")
    used = [chunks[n - 1] for n in result.cited_sources if 1 <= n <= len(chunks)]
    if used:
        print("\nSources:")
        for n, c in zip(result.cited_sources, used):
            print(f"  [{n}] {c.metadata['source']} > {c.metadata.get('section', '')}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ask the PayIntel knowledge base")
    parser.add_argument("question", nargs="?", help="leave empty for interactive mode")
    parser.add_argument("--mode", choices=["bm25", "vector", "hybrid"], default="hybrid")
    parser.add_argument("--no-rerank", action="store_true")
    args = parser.parse_args()

    retriever = load_retriever()
    model = get_chat_model()

    if args.question:
        ask_once(args.question, retriever, model, args.mode, not args.no_rerank)
        return

    print("Ask the PayIntel knowledge base. Type 'exit' to quit.")
    while (question := input("\nQuestion: ").strip()).lower() not in {"exit", "quit"}:
        if question:
            ask_once(question, retriever, model, args.mode, not args.no_rerank)


if __name__ == "__main__":
    main()
