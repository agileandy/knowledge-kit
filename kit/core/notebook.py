"""Card C07 notebook: save answers from C05 ask, list them, delete them, export them. See BACKLOG.md."""

from __future__ import annotations

from datetime import datetime

from kit.core import store
from kit.core.ask import ask
from kit.core.search import citation_text

NAME = "notebook"
EMPTY = {"next_id": 1, "entries": []}


def load(data_dir) -> dict:
    data = store.load(data_dir, NAME, EMPTY)
    data.setdefault("entries", [])
    data.setdefault("next_id", max((entry["id"] for entry in data["entries"]), default=0) + 1)
    return data


def entries(data_dir) -> list[dict]:
    """The saved entries, newest first."""
    return list(reversed(load(data_dir)["entries"]))


def ask_and_save(config, question: str) -> dict | None:
    """Answer the question with C05 ask and save the entry. Return the entry.

    If no passage matches, return None and save nothing.
    An agent failure raises kit.core.agent.AgentError and saves nothing.
    """
    result = ask(config, question)
    if result["answer"] is None:
        return None
    citations = []
    for number in result["cited"]:
        passage = result["passages"][number - 1]
        citations.append({
            "number": number,
            "doc_id": passage["doc_id"],
            "citation": citation_text(passage),
            "passage": passage["passage"],
        })
    data = load(config.data_dir)
    entry = {
        "id": data["next_id"],
        "question": question,
        "answer": result["answer"],
        "citations": citations,
        "date": datetime.now().isoformat(timespec="seconds"),
    }
    data["entries"].append(entry)
    data["next_id"] += 1
    store.save(config.data_dir, NAME, data)
    return entry


def delete(data_dir, entry_id: int) -> bool:
    """Delete one entry. Return False if no entry has this id."""
    data = load(data_dir)
    kept = [entry for entry in data["entries"] if entry["id"] != entry_id]
    if len(kept) == len(data["entries"]):
        return False
    data["entries"] = kept
    store.save(data_dir, NAME, data)
    return True


def to_markdown(data_dir) -> str:
    """The notebook as one markdown file, newest first, with the citations under each answer."""
    parts = ["# Notebook\n"]
    for entry in entries(data_dir):
        parts.append(f"## {entry['question']}\n\n*{entry['date']}*\n\n{entry['answer']}\n")
        if entry["citations"]:
            lines = "\n".join(f"- [{c['number']}] {c['citation']}" for c in entry["citations"])
            parts.append(f"Citations:\n\n{lines}\n")
    return "\n".join(parts)
