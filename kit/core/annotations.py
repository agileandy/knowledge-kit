"""Card C17 annotations: personal notes about a document, apart from its text.

The data is in data/annotations.json:
{"next_id": int, "annotations": [{"id", "doc_id", "text", "date", "edited"?}, ...]}

Annotations are kept by document id. The library does not hold them, so search does not see them.
When a user removes a document, its annotations stay in the file (convention 10).
"""

from __future__ import annotations

from datetime import datetime

from kit.core import store

NAME = "annotations"


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def load(data_dir) -> dict:
    data = store.load(data_dir, NAME, {"next_id": 1, "annotations": []})
    data.setdefault("annotations", [])
    data.setdefault("next_id", max((n["id"] for n in data["annotations"]), default=0) + 1)
    return data


def for_document(data_dir, doc_id: str) -> list[dict]:
    """The annotations of one document, newest first."""
    notes = [n for n in load(data_dir)["annotations"] if n["doc_id"] == doc_id]
    return sorted(notes, key=lambda n: (n["date"], n["id"]), reverse=True)


def counts(data_dir) -> dict[str, int]:
    result: dict[str, int] = {}
    for note in load(data_dir)["annotations"]:
        result[note["doc_id"]] = result.get(note["doc_id"], 0) + 1
    return result


def get(data_dir, note_id: int) -> dict | None:
    return next((n for n in load(data_dir)["annotations"] if n["id"] == note_id), None)


def add(data_dir, doc_id: str, text: str) -> dict:
    data = load(data_dir)
    note = {"id": data["next_id"], "doc_id": doc_id, "text": text, "date": now()}
    data["next_id"] += 1
    data["annotations"].append(note)
    store.save(data_dir, NAME, data)
    return note


def edit(data_dir, note_id: int, text: str) -> bool:
    """Change the text. Keep the date when the user added the note, and record the edit date."""
    data = load(data_dir)
    note = next((n for n in data["annotations"] if n["id"] == note_id), None)
    if note is None:
        return False
    note["text"] = text
    note["edited"] = now()
    store.save(data_dir, NAME, data)
    return True


def delete(data_dir, note_id: int) -> bool:
    data = load(data_dir)
    kept = [n for n in data["annotations"] if n["id"] != note_id]
    if len(kept) == len(data["annotations"]):
        return False
    data["annotations"] = kept
    store.save(data_dir, NAME, data)
    return True
