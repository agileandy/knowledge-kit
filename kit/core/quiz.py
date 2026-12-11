"""Card C24 quiz: 3 questions and their answers about a document, from the agent. See BACKLOG.md.

The quizzes are in data/quiz.json: {"quizzes": {"<doc id>": {"questions": [...], "path": "..."}}}.
Each question is {"question": "...", "answer": "..."}.
The key is the document id, so a quiz comes back when the user adds the same file again.
"""

from __future__ import annotations

import json
import re

from kit.core import store
from kit.core.agent import run_agent

NAME = "quiz"
MAX_PASSAGES = 20
QUESTION_COUNT = 3

INSTRUCTIONS = (
    f"Write {QUESTION_COUNT} questions that test what a reader remembers from the document below. "
    "Give the answer to each question. Use only the text of the document. "
    f"Reply with only a JSON list of {QUESTION_COUNT} objects, with no other text, in this format: "
    '[{"question": "...", "answer": "..."}]'
)

_FENCE = re.compile(r"^```[a-zA-Z]*\s*\n(.*?)\n?```$", re.DOTALL)


class QuizError(Exception):
    """The agent reply is not valid quiz JSON."""


def _load(data_dir) -> dict:
    data = store.load(data_dir, NAME, {"quizzes": {}})
    data.setdefault("quizzes", {})
    return data


def get(data_dir, doc_id: str) -> list[dict] | None:
    """The kept questions of the document, or None."""
    entry = _load(data_dir)["quizzes"].get(doc_id)
    return entry["questions"] if entry else None


def build_prompt(document: dict) -> str:
    """The prompt: the instructions, the title and the first MAX_PASSAGES passages."""
    passages = "\n\n".join(document.get("passages", [])[:MAX_PASSAGES])
    return f"{INSTRUCTIONS}\n\nTitle: {document['title']}\n\nDocument:\n\n{passages}\n"


def parse_reply(reply: str) -> list[dict]:
    """The first QUESTION_COUNT questions in the agent reply.

    The reply is a JSON list of {"question", "answer"} objects, or an object with a "questions" list.
    A markdown code fence around the JSON is permitted. Any other reply raises QuizError.
    """
    text = reply.strip()
    fence = _FENCE.match(text)
    if fence:
        text = fence.group(1).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise QuizError(f"The agent reply is not valid JSON: {error}") from error
    if isinstance(data, dict):
        data = data.get("questions")
    if not isinstance(data, list):
        raise QuizError("The agent reply is not a list of questions.")

    questions = []
    for item in data[:QUESTION_COUNT]:
        if not isinstance(item, dict):
            raise QuizError("Each question in the agent reply must be an object.")
        question, answer = item.get("question"), item.get("answer")
        if not isinstance(question, str) or not isinstance(answer, str) or not question.strip():
            raise QuizError('Each question in the agent reply must have a "question" and an "answer" as text.')
        questions.append({"question": question.strip(), "answer": answer.strip()})
    if len(questions) < QUESTION_COUNT:
        raise QuizError(f"The agent reply has {len(questions)} questions, not {QUESTION_COUNT}.")
    return questions


def make_quiz(config, document: dict) -> list[dict]:
    """Get new questions from the agent, keep them, and return them.

    An agent failure raises kit.core.agent.AgentError. A reply that is not valid raises QuizError.
    In both cases, the old quiz does not change.
    """
    questions = parse_reply(run_agent(config, build_prompt(document)))
    data = _load(config.data_dir)
    data["quizzes"][document["id"]] = {"questions": questions, "path": document["path"]}
    store.save(config.data_dir, NAME, data)
    return questions
