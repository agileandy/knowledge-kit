"""Card C25 health: the problems in the library. See BACKLOG.md.

/health   4 lists, each with a count:
          - files in the library folder that are not in the library,
          - documents whose file is missing,
          - documents whose file changed after the last ingest,
          - documents with no passages.

The library keeps no ingest time and no file hash. A document "changed" when its file now gives a different
title or different passages from the stored document. This is the change that gives bad answers.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from kit import html
from kit.core import library

TITLE = "Health"
ORDER = 40


def _file_of(library_dir: Path, relative_path: str) -> Path | None:
    """The file of a document, or None if it is missing or not in the library folder."""
    root = library_dir.resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return None
    return path


def _changed(doc: dict, path: Path, library_dir: Path) -> bool:
    """True if the file now gives a different title or different passages from the stored document."""
    current = library.read_document(path, library_dir.resolve())
    return current["title"] != doc.get("title") or current["passages"] != doc.get("passages")


def check(documents: list[dict], library_dir) -> dict:
    """Find the problems in the library. Each list is sorted by path."""
    library_dir = Path(library_dir)
    stored = {doc.get("path") for doc in documents}
    on_disk = [path.relative_to(library_dir).as_posix() for path in library.find_files(library_dir)]

    missing, changed, no_passages = [], [], []
    for doc in sorted(documents, key=lambda d: d.get("path", "")):
        if not doc.get("passages"):
            no_passages.append(doc)
        try:
            path = _file_of(library_dir, doc.get("path", ""))
            if path is None:
                missing.append(doc)
            elif _changed(doc, path, library_dir):
                changed.append(doc)
        except OSError:
            missing.append(doc)

    return {
        "not_ingested": [path for path in on_disk if path not in stored],
        "missing": missing,
        "changed": changed,
        "no_passages": no_passages,
    }


def _doc_row(doc: dict) -> str:
    link = f'/library?id={quote(doc.get("id", ""))}'
    return (
        f'<li><a href="{html.escape(link)}">{html.escape(doc.get("title", ""))}</a> '
        f'<span class="cite">{html.escape(doc.get("path", ""))}</span></li>'
    )


def _section(heading: str, rows: list[str], advice: str) -> str:
    items = f"<ul>{''.join(rows)}</ul><p class=\"cite\">{html.escape(advice)}</p>" if rows else ""
    return f'<div class="card"><h2>{html.escape(heading)} ({len(rows)})</h2>{items}</div>'


def handle(request):
    problems = check(library.list_all(request.config.data_dir), request.config.library_dir)
    sections = [
        _section(
            "Files not in the library",
            [f"<li>{html.escape(path)}</li>" for path in problems["not_ingested"]],
            "Use the Ingest page to add these files.",
        ),
        _section(
            "Documents whose file is missing",
            [_doc_row(doc) for doc in problems["missing"]],
            "Answers can cite text that is not on the disk. Remove these documents on the Library page.",
        ),
        _section(
            "Documents whose file changed after the last ingest",
            [_doc_row(doc) for doc in problems["changed"]],
            "Answers use the old text. Use the Ingest page to read these files again.",
        ),
        _section(
            "Documents with no passages",
            [_doc_row(doc) for doc in problems["no_passages"]],
            "Search and Ask cannot find these documents.",
        ),
    ]
    total = sum(len(rows) for rows in problems.values())
    intro = "<p>No problems. The library and the files agree.</p>" if total == 0 else f"<p>{total} problems.</p>"
    return html.page(request, TITLE, intro + "".join(sections))
