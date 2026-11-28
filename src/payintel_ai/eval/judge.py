"""LLM-as-judge: use a model to score another model's answer against a rubric.

Rule-based checks (exact match, keyword rules) are cheap and objective but can't
judge free text. A judge model can, with a clear rubric and a reference answer.
Judges are not perfect: use a different (often cheaper) model than the one judged,
keep rubrics specific, and spot-check judge scores against human ratings.
"""

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field


class JudgeScores(BaseModel):
    faithfulness: int = Field(ge=1, le=5, description="5 = every claim is supported by the sources; 1 = mostly unsupported")
    relevance: int = Field(ge=1, le=5, description="5 = directly answers the question")
    correctness: int = Field(ge=1, le=5, description="5 = agrees with the reference answer on all key points")
    reasoning: str = Field(description="One or two sentences explaining the scores")


JUDGE_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", "You are a strict evaluator of answers from a payments-operations assistant. "
                   "Score the ANSWER using only the SOURCES and the REFERENCE. Penalise any claim "
                   "not supported by the sources (hallucination), even if it sounds plausible."),
        ("user", "QUESTION:\n{question}\n\nSOURCES:\n{sources}\n\nREFERENCE ANSWER:\n{reference}\n\nANSWER TO SCORE:\n{answer}"),
    ]
)


def judge(model, question: str, sources: str, reference: str, answer: str) -> JudgeScores:
    chain = JUDGE_PROMPT | model.with_structured_output(JudgeScores)
    return chain.invoke({"question": question, "sources": sources, "reference": reference, "answer": answer})
