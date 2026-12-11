"""Card C22 export: a zip file with a full copy of the library. See BACKLOG.md.

The zip file has:
  documents/<path>.md   each document file, with the extension changed to .md
  library.json          the library data file, as it is in data/library.json

This module only reads the library. It does not change it.
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path, PurePosixPath

from kit.core import library, store

FOLDER = "documents"


def safe_path(library_dir, relative_path: str) -> Path | None:
    """The file of a document, or None if it is missing or not in the library folder."""
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return None
    return path


def archive_name(relative_path: str, doc_id: str, used: set[str]) -> str:
    """The name of a document in the zip file. If the name is in use, the document id is added."""
    path = PurePosixPath(relative_path)
    name = f"{FOLDER}/{path.with_suffix('.md').as_posix()}"
    if name in used:
        name = f"{FOLDER}/{path.with_name(f'{path.stem}-{doc_id}.md').as_posix()}"
    return name


def build_zip(library_dir, data_dir) -> tuple[bytes, list[str]]:
    """Return the zip file and the paths of the documents that it could not read."""
    root = Path(library_dir).resolve()
    data = store.load(data_dir, library.NAME, {"documents": []})
    used: set[str] = set()
    missing: list[str] = []
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for doc in data.get("documents", []):
            path = safe_path(root, doc["path"])
            if path is None:
                missing.append(doc["path"])
                continue
            try:
                content = path.read_bytes()
            except OSError:
                missing.append(doc["path"])
                continue
            # The name comes from the real path, so it cannot point outside the zip folder.
            name = archive_name(path.relative_to(root).as_posix(), doc["id"], used)
            used.add(name)
            archive.writestr(name, content)
        archive.writestr("library.json", json.dumps(data, indent=2, ensure_ascii=False))
    return buffer.getvalue(), missing


def missing_documents(library_dir, data_dir) -> list[str]:
    """The paths of the documents in the library whose files the export cannot read."""
    return [doc["path"] for doc in library.list_all(data_dir) if safe_path(library_dir, doc["path"]) is None]
