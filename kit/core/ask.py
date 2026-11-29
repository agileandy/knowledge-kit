"""Card C05 ask: answer a question from the library, with citations. See BACKLOG.md."""

from __future__ import annotations

import re

from kit.core.agent import run_agent
from kit.core.search import search

NO_MATCH = "Nothing in your library matches this question."

PROMPT = """Answer the question. Use only the passages below.
Cite each passage that you use by its number, for example [2].
If the passages do not answer the question, say that the library does not have the answer.
Do not use tools. Do not change any files. Reply with the answer text only.

Question: {question}

Passages:
{passages}
"""


def build_prompt(question: str, passages: list[dict]) -> str:
    numbered = "\n\n".join(f"[{number}] {passage['text']}" for number, passage in enumerate(passages, start=1))
    return PROMPT.format(question=question, passages=numbered)


def ask(config, question: str, limit: int = 5) -> dict:
    """Return {"question", "answer", "passages", "cited", "message"}.

    "passages" are the search results that the prompt used, in order [1] to [n].
    "cited" are the passage numbers that the answer cites.
    If no passage matches, "answer" is None and the agent does not run.
    Raises AgentError if the agent fails.
    """
    passages = search(config.data_dir, question, limit=limit)
    if not passages:
        return {"question": question, "answer": None, "passages": [], "cited": [], "message": NO_MATCH}
    answer = run_agent(config, build_prompt(question, passages))
    numbers = {int(found) for found in re.findall(r"\[(\d+)\]", answer)}
    cited = sorted(number for number in numbers if 1 <= number <= len(passages))
    return {"question": question, "answer": answer, "passages": passages, "cited": cited, "message": ""}
