"""Card C19 summary: a short summary of a document from the agent. See BACKLOG.md.

The summaries are in data/summary.json: {"summaries": {"<doc id>": {"summary": "...", "path": "..."}}}.
The key is the document id, so a summary comes back when the user adds the same file again.
"""

from __future__ import annotations

from kit.core import store
from kit.core.agent import run_agent

NAME = "summary"
MAX_PASSAGES = 20
MAX_WORDS = 150

INSTRUCTIONS = (
    f"Write a summary of the document below in {MAX_WORDS} words or less. "
    "Use only the text of the document. "
    "Reply with only the summary, as plain text."
)


def _load(data_dir) -> dict:
    data = store.load(data_dir, NAME, {"summaries": {}})
    data.setdefault("summaries", {})
    return data


def get(data_dir, doc_id: str) -> str | None:
    """The kept summary of the document, or None."""
    entry = _load(data_dir)["summaries"].get(doc_id)
    return entry["summary"] if entry else None


def build_prompt(document: dict) -> str:
    """The prompt: the instructions, the title and the first MAX_PASSAGES passages."""
    passages = "\n\n".join(document.get("passages", [])[:MAX_PASSAGES])
    return f"{INSTRUCTIONS}\n\nTitle: {document['title']}\n\nDocument:\n\n{passages}\n"


def limit_words(text: str, limit: int = MAX_WORDS) -> str:
    """The text, cut to the first `limit` words if it is longer."""
    words = text.split()
    if len(words) <= limit:
        return text.strip()
    return " ".join(words[:limit])


def summarize(config, document: dict) -> str:
    """Get a new summary from the agent, keep it, and return it.

    An agent failure raises kit.core.agent.AgentError. The old summary does not change.
    """
    summary = limit_words(run_agent(config, build_prompt(document)))
    data = _load(config.data_dir)
    data["summaries"][document["id"]] = {"summary": summary, "path": document["path"]}
    store.save(config.data_dir, NAME, data)
    return summary
