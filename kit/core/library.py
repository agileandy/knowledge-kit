"""Card C02 ingest: the library of documents. See BACKLOG.md.

The library is in data/library.json: {"documents": [document, ...]}.
A document is {"id", "title", "path", "passages": [{"id", "text", "section", "line"}, ...]}.
Card C04 citations adds "section" and "line" to each passage.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from kit.core import store
from kit.core.passages import HEADING, split_with_citations

DOCUMENT_TYPES = {".md", ".txt"}


def _load(data_dir) -> dict:
    return store.load(data_dir, "library", {"documents": []})


def _save(data_dir, data: dict) -> None:
    store.save(data_dir, "library", data)


def title_of(text: str, fallback: str) -> str:
    """The first markdown heading in the text, or the fallback."""
    for line in text.splitlines():
        match = HEADING.match(line.strip())
        if match:
            return match.group(1)
    return fallback


def make_document(path: str, title: str, text: str) -> dict:
    """Make a document. The id comes from the path, so the same path gives the same id."""
    doc_id = hashlib.sha1(path.encode("utf-8")).hexdigest()[:12]
    passages = [{"id": f"{doc_id}-{number}", **part} for number, part in enumerate(split_with_citations(text))]
    return {"id": doc_id, "title": title, "path": path, "passages": passages}


def citation(title: str, section: str, line: int) -> str:
    """The citation text for a passage: "Title > Section, line N"."""
    return f"{title} > {section}, line {line}" if section else f"{title}, line {line}"


def upgrade(data_dir, library_dir) -> bool:
    """If a passage has no citation fields, remove the old documents and ingest again. Return True if it did."""
    documents = list_all(data_dir)
    if all("line" in passage for document in documents for passage in document["passages"]):
        return False
    store.save(data_dir, "library", {"documents": []})
    ingest_folder(data_dir, library_dir)
    return True


def add(data_dir, document: dict) -> None:
    """Add a document. A document with the same id is replaced."""
    data = _load(data_dir)
    data["documents"] = [d for d in data["documents"] if d["id"] != document["id"]] + [document]
    _save(data_dir, data)


def get(data_dir, doc_id: str) -> dict | None:
    return next((d for d in _load(data_dir)["documents"] if d["id"] == doc_id), None)


def list_all(data_dir) -> list[dict]:
    return _load(data_dir)["documents"]


def remove(data_dir, doc_id: str) -> bool:
    """Remove a document from the library. The file on the disk does not change."""
    data = _load(data_dir)
    kept = [d for d in data["documents"] if d["id"] != doc_id]
    if len(kept) == len(data["documents"]):
        return False
    data["documents"] = kept
    _save(data_dir, data)
    return True


def ingest_folder(data_dir, library_dir) -> int:
    """Read each .md and .txt file in library_dir and its subfolders. Return the number of files read."""
    library_dir = Path(library_dir)
    data = _load(data_dir)
    by_id = {d["id"]: d for d in data["documents"]}
    count = 0
    for file in sorted(library_dir.rglob("*")):
        if not file.is_file() or file.suffix.lower() not in DOCUMENT_TYPES:
            continue
        text = file.read_text(encoding="utf-8", errors="replace")
        document = make_document(file.relative_to(library_dir).as_posix(), title_of(text, file.stem), text)
        by_id[document["id"]] = document
        count += 1
    data["documents"] = list(by_id.values())
    _save(data_dir, data)
    return count
