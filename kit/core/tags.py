"""Card C09 tags: group documents with tags. See BACKLOG.md.

The tags are in data/tags.json: {"documents": {"<doc id>": ["tag", ...]}}.
The tags of a removed document stay in the file, but the functions here do not return them (convention 10).
"""

from __future__ import annotations

import re

from kit.core import library, store

NAME = "tags"
SPACES = re.compile(r"\s+")


def normalise(tag: str) -> str:
    """Lower case, with each run of spaces changed to one hyphen. Raise ValueError if the tag is empty."""
    result = SPACES.sub("-", tag.strip().lower())
    if not result:
        raise ValueError("A tag cannot be empty")
    return result


def _load(data_dir) -> dict:
    return store.load(data_dir, NAME, {"documents": {}})


def tags_of(data_dir, doc_id: str) -> list[str]:
    """The tags of one document, sorted."""
    return sorted(_load(data_dir)["documents"].get(doc_id, []))


def add(data_dir, doc_id: str, tag: str) -> str:
    """Add a tag to a document in the library. Return the normalised tag. Raise KeyError for an unknown document."""
    tag = normalise(tag)
    if library.get(data_dir, doc_id) is None:
        raise KeyError(doc_id)
    data = _load(data_dir)
    current = data["documents"].setdefault(doc_id, [])
    if tag not in current:
        current.append(tag)
        current.sort()
        store.save(data_dir, NAME, data)
    return tag


def remove(data_dir, doc_id: str, tag: str) -> bool:
    """Remove a tag from a document. Return False if the document does not have the tag."""
    tag = normalise(tag)
    data = _load(data_dir)
    current = data["documents"].get(doc_id, [])
    if tag not in current:
        return False
    current.remove(tag)
    if not current:
        del data["documents"][doc_id]
    store.save(data_dir, NAME, data)
    return True


def _visible(data_dir) -> list[tuple[dict, list[str]]]:
    """Each document in the library with its tags. Documents that are not in the library are not here."""
    tagged = _load(data_dir)["documents"]
    return [(doc, sorted(tagged.get(doc["id"], []))) for doc in library.list_all(data_dir)]


def counts(data_dir) -> list[tuple[str, int]]:
    """Each tag with the number of library documents that have it, sorted by tag."""
    totals: dict[str, int] = {}
    for _doc, doc_tags in _visible(data_dir):
        for tag in doc_tags:
            totals[tag] = totals.get(tag, 0) + 1
    return sorted(totals.items())


def documents_with(data_dir, tag: str) -> list[dict]:
    """The library documents that have this tag, sorted by title."""
    try:
        tag = normalise(tag)
    except ValueError:
        return []
    found = [doc for doc, doc_tags in _visible(data_dir) if tag in doc_tags]
    return sorted(found, key=lambda doc: doc["title"].lower())


def documents_and_tags(data_dir) -> list[tuple[dict, list[str]]]:
    """Each library document with its tags, sorted by title."""
    return sorted(_visible(data_dir), key=lambda pair: pair[0]["title"].lower())
