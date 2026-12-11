"""Card C16 reading-list: the Reading list page. See BACKLOG.md.

/reading-list                          the documents, grouped by status
POST /reading-list id=<id> status=<s>  changes the status of one document
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library, reading_list

TITLE = "Reading list"
ORDER = 60


def _form(doc: dict, current: str) -> str:
    options = "".join(
        f'<option value="{html.escape(name)}"{" selected" if name == current else ""}>{html.escape(name)}</option>'
        for name in reading_list.STATUSES
    )
    return (
        '<form method="post" action="/reading-list" style="display:inline">'
        f'<input type="hidden" name="id" value="{html.escape(doc["id"])}">'
        f'<select name="status">{options}</select> <button type="submit">Change</button></form>'
    )


def _item(doc: dict, current: str) -> str:
    link = f'<a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a>'
    return f"<li>{link} {_form(doc, current)}</li>"


def show(request, message: str = ""):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    if not documents:
        return html.page(request, TITLE, message + "<p>The library is empty.</p>")
    body = message
    for name, docs in reading_list.grouped(request.config.data_dir, documents).items():
        items = "".join(_item(doc, name) for doc in docs)
        body += f"<h2>{html.escape(name.capitalize())}</h2>"
        body += f"<ul>{items}</ul>" if items else "<p>Nothing here.</p>"
    return html.page(request, TITLE, body)


def change(request):
    doc_id = request.form.get("id", "")
    value = request.form.get("status", "")
    if library.get(request.config.data_dir, doc_id) is None:
        return show(request, '<p class="error">Document not found.</p>')
    try:
        reading_list.set_status(request.config.data_dir, doc_id, value)
    except ValueError as error:
        return show(request, f'<p class="error">{html.escape(str(error))}</p>')
    except OSError as error:
        return show(request, f'<p class="error">Could not save the status: {html.escape(str(error))}</p>')
    return show(request)


def handle(request):
    if request.method == "POST":
        return change(request)
    return show(request)
