"""Card C08 library: list, open and remove documents."""

from __future__ import annotations

from pathlib import Path

from kit import html
from kit.core import library
from kit.core.passages import OVERLAP

TITLE = "Library"
ORDER = 12


def full_text(config, document: dict) -> str:
    """The text of the file if it exists. Otherwise the passages, without the overlap words."""
    file = Path(config.library_dir) / document["path"]
    if file.is_file():
        return file.read_text(encoding="utf-8", errors="replace")
    texts = [passage["text"] for passage in document["passages"]]
    if not texts:
        return ""
    rest = [" ".join(text.split()[OVERLAP:]) for text in texts[1:]]
    return " ".join([texts[0], *rest]).strip()


def listing(request) -> str:
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: d["title"].lower())
    if not documents:
        return '<p>The library is empty. Use <a href="/ingest">Ingest</a> or <a href="/import-url">Import</a>.</p>'
    rows = "".join(
        f'<tr><td><a href="/library?id={html.escape(d["id"])}">{html.escape(d["title"])}</a></td>'
        f'<td class="cite">{html.escape(d["path"])}</td><td>{len(d["passages"])} passages</td></tr>'
        for d in documents
    )
    return f"<table>{rows}</table>"


def remove_form(document: dict, confirm: bool) -> str:
    hidden = '<input type="hidden" name="confirm" value="yes">' if confirm else ""
    label = "Yes, remove it" if confirm else "Remove"
    return (
        '<form method="post" action="/library"><input type="hidden" name="action" value="remove">'
        f'<input type="hidden" name="id" value="{html.escape(document["id"])}">{hidden}<button>{label}</button></form>'
    )


def handle(request):
    config = request.config
    if request.method == "POST" and request.form.get("action") == "remove":
        document = library.get(config.data_dir, request.form.get("id", ""))
        if document is None:
            return html.page(request, "Library", listing(request))
        if request.form.get("confirm") != "yes":
            body = (
                f"<p>Confirm: remove {html.escape(document['title'])} from the library? "
                "The file on the disk does not change.</p>" + remove_form(document, confirm=True)
            )
            return html.page(request, "Library", body)
        library.remove(config.data_dir, document["id"])
        message = f'<div class="card"><p>Removed {html.escape(document["title"])}.</p></div>'
        return html.page(request, "Library", message + listing(request))

    doc_id = request.query.get("id")
    if doc_id:
        document = library.get(config.data_dir, doc_id)
        if document is None:
            return html.page(request, "Document not found", "<p>This document is not in the library.</p>", status=404)
        body = (
            f'<p class="cite">{html.escape(document["path"])}</p>'
            f'<div class="card"><pre style="white-space: pre-wrap">{html.escape(full_text(config, document))}</pre></div>'
            + remove_form(document, confirm=False)
        )
        return html.page(request, document["title"], body)
    return html.page(request, "Library", listing(request))
