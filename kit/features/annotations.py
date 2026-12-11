"""Card C17 annotations: the Annotations page. See BACKLOG.md.

/annotations                       each document with its annotation count
/annotations?doc=<id>              the annotations of one document, newest first, and an add form
/annotations?doc=<id>&edit=<n>     the same page, with an edit form for annotation n
POST /annotations action=add|edit|delete doc=<id> [id=<n>] [text=...]
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import annotations, library

TITLE = "Annotations"
ORDER = 45

NOT_FOUND = "Document not found"
NO_NOTE = "This annotation does not exist."
EMPTY = "Type the text of the annotation."


def _error(text: str) -> str:
    return f'<p class="error">{html.escape(text)}</p>'


def _doc_url(doc_id: str) -> str:
    return f"/annotations?doc={html.escape(quote(doc_id))}"


def index_page(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda d: d["title"].lower())
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    counts = annotations.counts(request.config.data_dir)
    rows = "".join(
        f'<tr><td><a href="{_doc_url(d["id"])}">{html.escape(d["title"])}</a></td>'
        f'<td>{counts.get(d["id"], 0)} annotations</td></tr>'
        for d in documents
    )
    body = "<p>Select a document to read and write its annotations.</p>" f"<table>{rows}</table>"
    return html.page(request, TITLE, body)


def _hidden(doc_id: str, action: str, note_id: int | None = None) -> str:
    fields = f'<input type="hidden" name="action" value="{action}"><input type="hidden" name="doc" value="{html.escape(doc_id)}">'
    if note_id is not None:
        fields += f'<input type="hidden" name="id" value="{note_id}">'
    return fields


def _note_html(doc_id: str, note: dict, editing: bool) -> str:
    date = html.escape(note["date"].replace("T", " "))
    if note.get("edited"):
        date += f" (edited {html.escape(note['edited'].replace('T', ' '))})"
    if editing:
        return (
            '<div class="card"><form method="post" action="/annotations">'
            f'{_hidden(doc_id, "edit", note["id"])}'
            f'<textarea name="text" rows="4">{html.escape(note["text"])}</textarea>'
            f'<button type="submit">Save</button> <a href="{_doc_url(doc_id)}">Cancel</a></form></div>'
        )
    return (
        f'<div class="card"><p class="cite">{date}</p>'
        f'<p>{html.escape(note["text"])}</p>'
        f'<a href="{_doc_url(doc_id)}&amp;edit={note["id"]}">Edit</a> '
        f'<form method="post" action="/annotations" style="display:inline">{_hidden(doc_id, "delete", note["id"])}'
        '<button type="submit">Delete</button></form></div>'
    )


def document_page(request, doc_id: str, message: str = "", edit_id: int | None = None):
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None:
        return html.page(request, NOT_FOUND, message + f"<p>{NOT_FOUND}.</p>", status=404)
    notes = annotations.for_document(request.config.data_dir, doc_id)
    items = "".join(_note_html(doc_id, n, n["id"] == edit_id) for n in notes) or "<p>No annotations.</p>"
    form = (
        f'<form method="post" action="/annotations">{_hidden(doc_id, "add")}'
        '<textarea name="text" rows="4" placeholder="Write a note about this document"></textarea>'
        '<button type="submit">Add</button></form>'
    )
    header = f'<p class="cite">{html.escape(doc["path"])} - <a href="/annotations">All documents</a></p>'
    return html.page(request, f"Annotations: {doc['title']}", header + message + form + items)


def _note_id(value: str) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _owned(request, doc_id: str, note_id: int | None) -> bool:
    note = annotations.get(request.config.data_dir, note_id) if note_id is not None else None
    return note is not None and note["doc_id"] == doc_id


def post(request):
    data_dir = request.config.data_dir
    form = request.form
    doc_id = form.get("doc", "")
    action = form.get("action", "")
    text = form.get("text", "").strip()
    if library.get(data_dir, doc_id) is None:
        return document_page(request, doc_id)
    if action == "add":
        if not text:
            return document_page(request, doc_id, _error(EMPTY))
        annotations.add(data_dir, doc_id, text)
        return document_page(request, doc_id)
    note_id = _note_id(form.get("id", ""))
    if not _owned(request, doc_id, note_id):
        return document_page(request, doc_id, _error(NO_NOTE))
    if action == "edit":
        if not text:
            return document_page(request, doc_id, _error(EMPTY), edit_id=note_id)
        annotations.edit(data_dir, note_id, text)
        return document_page(request, doc_id)
    if action == "delete":
        annotations.delete(data_dir, note_id)
        return document_page(request, doc_id)
    return document_page(request, doc_id, _error("Unknown action."))


def handle(request):
    if request.method == "POST":
        return post(request)
    doc_id = request.query.get("doc")
    if doc_id is None:
        return index_page(request)
    return document_page(request, doc_id, edit_id=_note_id(request.query.get("edit")))
