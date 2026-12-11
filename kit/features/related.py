"""Card C20 related: the Related page. See BACKLOG.md.

/related              the list of documents
/related?id=<id>      the 5 documents most similar to one document, with a score
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library
from kit.core import related as core

TITLE = "Related"
ORDER = 40

NOT_FOUND = "Document not found"
BACK = '<p><a href="/related">Back to the documents</a></p>'


def _link(doc_id: str, title: str) -> str:
    return f'<a href="/related?id={html.escape(quote(doc_id))}">{html.escape(title)}</a>'


def list_page(request, documents: list[dict]):
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    rows = "".join(
        f"<li>{_link(doc['id'], doc['title'])}</li>"
        for doc in sorted(documents, key=lambda doc: doc["title"].lower())
    )
    return html.page(request, TITLE, f"<p>Select a document to see the related documents.</p><ul>{rows}</ul>")


def related_page(request, doc: dict, documents: list[dict]):
    results = core.related(documents, doc["id"])
    body = f'<p class="cite">{html.escape(doc["path"])}</p>{BACK}'
    if not results:
        body += "<p>No related documents.</p>"
    else:
        rows = "".join(
            f'<li>{_link(result["doc_id"], result["title"])} <span class="cite">score {result["score"]:.3f}</span></li>'
            for result in results
        )
        body += f'<div class="card"><ol>{rows}</ol></div>'
    return html.page(request, f"Related: {doc['title']}", body)


def handle(request):
    documents = library.list_all(request.config.data_dir)
    doc_id = request.query.get("id")
    if doc_id is None:
        return list_page(request, documents)
    doc = next((document for document in documents if document["id"] == doc_id), None)
    if doc is None:
        return html.page(request, NOT_FOUND, f'<p class="error">{NOT_FOUND}.</p>{BACK}', status=404)
    return related_page(request, doc, documents)
