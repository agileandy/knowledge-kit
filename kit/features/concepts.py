"""Card C26 concepts: the Concepts page. See BACKLOG.md.

/concepts                         each concept with its document count, and the errors
POST /concepts action=one id=<id> the agent gets the concepts of one document
POST /concepts action=all         the agent gets the concepts of each document
"""

from __future__ import annotations

from kit import html
from kit.core import concepts as core
from kit.core import library

TITLE = "Concepts"
ORDER = 40

NOT_FOUND = "Document not found"


def _forms(documents: list[dict]) -> str:
    options = "".join(
        f'<option value="{html.escape(doc["id"])}">{html.escape(doc["title"])}</option>' for doc in documents
    )
    return (
        '<div class="card"><form method="post" action="/concepts">'
        f'<label>Document <select name="id">{options}</select></label> '
        '<button type="submit" name="action" value="one">Get concepts for this document</button></form>'
        '<form method="post" action="/concepts">'
        '<p><button type="submit" name="action" value="all">Get concepts for all documents</button></p>'
        '<p class="cite">The agent reads each document. This can take some minutes.</p></form></div>'
    )


def _errors_html(documents: list[dict], errors: dict[str, str]) -> str:
    if not errors:
        return ""
    titles = {doc["id"]: doc["title"] for doc in documents}
    items = "".join(
        f"<li>{html.escape(titles[doc_id])}: {html.escape(message)}</li>" for doc_id, message in errors.items()
    )
    return f'<div class="error"><p>Could not get the concepts of these documents:</p><ul>{items}</ul></div>'


def _table(concepts: list[dict]) -> str:
    if not concepts:
        return "<p>No concepts yet. Get the concepts for a document, or for all documents.</p>"
    rows = "".join(
        f'<tr><td>{html.escape(c["name"])}</td><td>{html.escape(c["description"])}</td>'
        f'<td>{len(c["documents"])}</td></tr>'
        for c in concepts
    )
    return (
        "<table><thead><tr><th>Concept</th><th>Description</th><th>Documents</th></tr></thead>"
        f"<tbody>{rows}</tbody></table>"
    )


def concepts_page(request, message: str = ""):
    data_dir = request.config.data_dir
    documents = sorted(library.list_all(data_dir), key=lambda doc: doc["title"].lower())
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    body = (
        message
        + _errors_html(documents, core.errors(data_dir))
        + _forms(documents)
        + _table(core.all_concepts(data_dir))
    )
    return html.page(request, TITLE, body)


def _run(request):
    form = request.form
    if form.get("action") == "all":
        errors = core.extract_all(request.config)
        count = len(library.list_all(request.config.data_dir))
        return concepts_page(request, f"<p>Read {count} documents. {len(errors)} had an error.</p>")
    doc = library.get(request.config.data_dir, form.get("id", ""))
    if doc is None:
        body = f'<p class="error">{NOT_FOUND}.</p><p><a href="/concepts">Back to the concepts</a></p>'
        return html.page(request, NOT_FOUND, body, status=404)
    error = core.extract(request.config, doc)
    status = "had an error" if error else "is complete"
    return concepts_page(request, f"<p>The document {html.escape(doc['title'])} {status}.</p>")


def handle(request):
    if request.method == "POST":
        return _run(request)
    return concepts_page(request)
