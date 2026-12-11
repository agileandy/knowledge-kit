"""Card C08 library: list, open and remove documents. See BACKLOG.md.

/library                 the list of documents, sorted by title
/library?id=<id>         the document page, with the full text
/library?remove=<id>     asks the user to confirm the remove
POST /library remove=<id> confirm=yes   removes the document. The file on the disk does not change.
"""

from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from kit import html
from kit.core import library

TITLE = "Library"
ORDER = 15

NOT_FOUND = "Document not found"


def _link(doc: dict) -> str:
    return f'<a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a>'


def _row(doc: dict) -> str:
    count = len(doc.get("passages", []))
    return (
        f"<tr><td>{_link(doc)}</td>"
        f'<td class="cite">{html.escape(doc["path"])}</td>'
        f"<td>{count} passages</td>"
        f'<td><a href="/library?remove={html.escape(quote(doc["id"]))}">Remove</a></td></tr>'
    )


def list_page(request, notice: str = ""):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    if not documents:
        return html.page(request, TITLE, notice + "<p>The library is empty.</p>")
    rows = "".join(_row(doc) for doc in documents)
    body = (
        f"{notice}<p>{len(documents)} documents.</p>"
        "<table><tr><th>Title</th><th>Path</th><th>Passages</th><th></th></tr>"
        f"{rows}</table>"
    )
    return html.page(request, TITLE, body)


def read_text(library_dir, relative_path: str) -> str:
    """The text of a document file. Raise OSError if the file is missing or not in the library folder."""
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise FileNotFoundError(f"File not found: {relative_path}")
    return path.read_text(encoding="utf-8", errors="replace")


def document_page(request, doc_id: str):
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None:
        return html.page(request, NOT_FOUND, f"<p>{NOT_FOUND}.</p>", status=404)
    header = (
        f'<p class="cite">{html.escape(doc["path"])} - {len(doc.get("passages", []))} passages</p>'
        '<p><a href="/library">Back to the library</a></p>'
    )
    try:
        text = read_text(request.config.library_dir, doc["path"])
    except OSError as error:
        return html.page(request, doc["title"], header + f'<p class="error">{html.escape(str(error))}</p>')
    return html.page(request, doc["title"], header + f'<pre class="card">{html.escape(text)}</pre>')


def confirm_page(request, doc_id: str):
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None:
        return html.page(request, NOT_FOUND, f"<p>{NOT_FOUND}.</p>", status=404)
    body = (
        f"<p>Remove <strong>{html.escape(doc['title'])}</strong> from the library? "
        "The file on the disk does not change.</p>"
        '<form method="post" action="/library">'
        f'<input type="hidden" name="remove" value="{html.escape(doc_id)}">'
        '<input type="hidden" name="confirm" value="yes">'
        '<button type="submit">Remove</button> <a href="/library">Cancel</a></form>'
    )
    return html.page(request, "Remove document", body)


def remove(request):
    doc_id = request.form.get("remove", "")
    if request.form.get("confirm") != "yes":
        return confirm_page(request, doc_id)
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None or not library.remove(request.config.data_dir, doc_id):
        return list_page(request, f'<p class="error">{NOT_FOUND}.</p>')
    return list_page(request, f'<div class="card"><p>Removed {html.escape(doc["title"])}.</p></div>')


def handle(request):
    if request.method == "POST":
        return remove(request)
    if "remove" in request.query:
        return confirm_page(request, request.query["remove"])
    if "id" in request.query:
        return document_page(request, request.query["id"])
    return list_page(request)
