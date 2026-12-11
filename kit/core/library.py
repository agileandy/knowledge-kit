"""Card C02 ingest: the library of documents. See BACKLOG.md.

The library is in data/library.json: {"documents": [{"id", "title", "path", "passages", "citations"}, ...]}.
"citations" (card C04) has one {"doc_id", "section", "line"} for each passage, in the same order.
Only this module changes the library file.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from kit.core import store
from kit.core.passages import HEADING, passage_citations, split_passages

NAME = "library"
EXTENSIONS = {".md", ".txt"}


def _load(data_dir) -> dict:
    return store.load(data_dir, NAME, {"documents": []})


def list_all(data_dir) -> list[dict]:
    """Return all documents in the library."""
    return _load(data_dir)["documents"]


def get(data_dir, doc_id: str) -> dict | None:
    """Return the document with this id, or None."""
    return next((doc for doc in list_all(data_dir) if doc["id"] == doc_id), None)


def add(data_dir, document: dict) -> None:
    """Add a document. A document with the same id is replaced."""
    add_many(data_dir, [document])


def add_many(data_dir, documents: list[dict]) -> None:
    """Add several documents with one write. A document with the same id is replaced."""
    library = _load(data_dir)
    by_id = {doc["id"]: doc for doc in library["documents"]}
    for document in documents:
        by_id[document["id"]] = document
    library["documents"] = list(by_id.values())
    store.save(data_dir, NAME, library)


def remove(data_dir, doc_id: str) -> bool:
    """Remove the document with this id. Return False if the library does not have it."""
    library = _load(data_dir)
    kept = [doc for doc in library["documents"] if doc["id"] != doc_id]
    if len(kept) == len(library["documents"]):
        return False
    library["documents"] = kept
    store.save(data_dir, NAME, library)
    return True


def document_id(relative_path: str) -> str:
    """A stable id from the path in the library folder. The same file always gets the same id."""
    return hashlib.sha1(relative_path.encode("utf-8")).hexdigest()[:12]


def title_of(text: str, path: Path) -> str:
    """The first markdown heading, or the file name with no extension."""
    for line in text.splitlines():
        match = HEADING.match(line.strip())
        if match:
            return match.group(1)
    return path.stem


def read_document(path: Path, library_dir: Path) -> dict:
    """Make a document from one file."""
    text = path.read_text(encoding="utf-8", errors="replace")
    relative = path.relative_to(library_dir).as_posix()
    doc_id = document_id(relative)
    return {
        "id": doc_id,
        "title": title_of(text, path),
        "path": relative,
        "passages": split_passages(text),
        "citations": [{"doc_id": doc_id, **citation} for citation in passage_citations(text)],
    }


def find_files(library_dir) -> list[Path]:
    """Each .md and .txt file in the library folder and its subfolders, sorted by path."""
    folder = Path(library_dir)
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)


def ingest(library_dir, data_dir) -> int:
    """Read each document in the library folder into the library. Return the number of files read."""
    library_dir = Path(library_dir)
    documents = [read_document(path, library_dir) for path in find_files(library_dir)]
    add_many(data_dir, documents)
    return len(documents)


def ensure_citations(library_dir, data_dir) -> bool:
    """Card C04: if a document has no citation fields, ingest the library again. Return True if it did."""
    if all("citations" in doc for doc in list_all(data_dir)):
        return False
    ingest(library_dir, data_dir)
    return True
