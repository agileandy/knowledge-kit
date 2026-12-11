"""Card C05 ask: answer a question from the library, with citations. See BACKLOG.md."""

from __future__ import annotations

import re

from kit.core import library
from kit.core.agent import run_agent
from kit.core.search import citation_text, search

MAX_PASSAGES = 5

INSTRUCTIONS = (
    "Answer the question with only the numbered passages below. "
    "Do not use other knowledge. "
    "Cite each passage that you use by its number in square brackets, for example [1]. "
    "If the passages do not answer the question, say so."
)

CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


def build_prompt(question: str, passages: list[dict]) -> str:
    """The prompt: the instructions, the question, and the passages numbered [1] to [N]."""
    numbered = "\n\n".join(
        f"[{number}] {citation_text(passage)}\n{passage['passage']}"
        for number, passage in enumerate(passages, start=1)
    )
    return f"{INSTRUCTIONS}\n\nQuestion: {question}\n\nPassages:\n\n{numbered}\n"


def cited_numbers(answer: str, count: int) -> list[int]:
    """The passage numbers that the answer cites, in order of first use. Only 1 to count."""
    numbers: list[int] = []
    for group in CITATION.findall(answer):
        for part in group.split(","):
            number = int(part)
            if 1 <= number <= count and number not in numbers:
                numbers.append(number)
    return numbers


def ask(config, question: str) -> dict:
    """Answer the question. Return {"answer", "passages", "cited"}.

    If no passage matches, "answer" is None and the agent does not run.
    An agent failure raises kit.core.agent.AgentError.
    """
    passages = search(library.list_all(config.data_dir), question, limit=MAX_PASSAGES)
    if not passages:
        return {"answer": None, "passages": [], "cited": []}
    answer = run_agent(config, build_prompt(question, passages))
    return {"answer": answer, "passages": passages, "cited": cited_numbers(answer, len(passages))}
