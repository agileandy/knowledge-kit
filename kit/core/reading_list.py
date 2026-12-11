"""Card C16 reading-list: the read status of each document. See BACKLOG.md.

The statuses are in data/reading-list.json, as {document id: status}.
A document with no entry has the status "to read".
"""

from __future__ import annotations

from kit.core import store

NAME = "reading-list"
STATUSES = ("to read", "reading", "done")
DEFAULT = STATUSES[0]


def _load(data_dir) -> dict:
    data = store.load(data_dir, NAME, {})
    return data if isinstance(data, dict) else {}


def status(data_dir, doc_id: str) -> str:
    """The status of one document. An unknown or bad value gives the default."""
    value = _load(data_dir).get(doc_id, DEFAULT)
    return value if value in STATUSES else DEFAULT


def set_status(data_dir, doc_id: str, value: str) -> None:
    """Save the status of one document. Raise ValueError if the status is not known."""
    if value not in STATUSES:
        raise ValueError(f"Unknown status: {value}")
    data = _load(data_dir)
    data[doc_id] = value
    store.save(data_dir, NAME, data)


def grouped(data_dir, documents: list[dict]) -> dict[str, list[dict]]:
    """The documents grouped by status, in the order of STATUSES."""
    data = _load(data_dir)
    groups: dict[str, list[dict]] = {name: [] for name in STATUSES}
    for doc in documents:
        value = data.get(doc["id"], DEFAULT)
        groups[value if value in STATUSES else DEFAULT].append(doc)
    return groups
