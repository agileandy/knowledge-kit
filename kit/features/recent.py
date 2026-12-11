"""Card C41 recent: the documents that changed most recently. See BACKLOG.md.

/recent   the 10 documents with the newest file modification time, newest first.
          Each row shows the title, the path and the date and time of the change.
          A document whose file is not on the disk shows "File not found" and comes after the others.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from kit import html
from kit.core import library

TITLE = "Recent"
ORDER = 40

LIMIT = 10
NOT_FOUND = "File not found"


def modified_time(library_dir, relative_path: str) -> float | None:
    """The modification time of a document file, or None if it is missing or not in the library folder."""
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root):
        return None
    try:
        return path.stat().st_mtime if path.is_file() else None
    except OSError:
        return None


def newest(documents: list[dict], library_dir, limit: int = LIMIT) -> list[tuple[dict, float | None]]:
    """The documents with the newest file times first. Documents with no file come last."""
    timed = [(doc, modified_time(library_dir, doc["path"])) for doc in documents]
    timed.sort(key=lambda item: (item[1] is None, -(item[1] or 0.0), item[0]["title"].lower()))
    return timed[:limit]


def _when(mtime: float | None) -> str:
    if mtime is None:
        return NOT_FOUND
    return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")


def handle(request):
    documents = library.list_all(request.config.data_dir)
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")

    rows = "".join(
        f'<tr class="doc"><td><a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a></td>'
        f"<td>{html.escape(doc['path'])}</td><td>{html.escape(_when(mtime))}</td></tr>"
        for doc, mtime in newest(documents, request.config.library_dir)
    )
    body = (
        f'<div class="card"><table id="recent"><tr><th>Title</th><th>Path</th><th>Changed</th></tr>'
        f"{rows}</table></div>"
    )
    return html.page(request, TITLE, body)
