"""Card C19 summary: the Summary page. See BACKLOG.md.

/summary                         the list of documents
/summary?id=<id>                 the summary of one document. If there is no summary, the agent makes one.
POST /summary id=<id>            "Refresh": the agent makes a new summary
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library
from kit.core import summary as core
from kit.core.agent import AgentError

TITLE = "Summary"
ORDER = 40

NOT_FOUND = "Document not found"


def list_page(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    rows = "".join(
        f'<li><a href="/summary?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a></li>'
        for doc in documents
    )
    return html.page(request, TITLE, f"<p>Select a document to see its summary.</p><ul>{rows}</ul>")


def _refresh_form(doc: dict) -> str:
    return (
        '<form method="post" action="/summary">'
        f'<input type="hidden" name="id" value="{html.escape(doc["id"])}">'
        '<button type="submit" name="action" value="refresh">Refresh</button></form>'
    )


def summary_page(request, doc: dict, refresh: bool):
    summary = core.get(request.config.data_dir, doc["id"])
    error = ""
    if refresh or summary is None:
        try:
            summary = core.summarize(request.config, doc)
        except (AgentError, OSError) as failure:
            error = f'<p class="error">Could not get a summary: {html.escape(str(failure))}</p>'
    body = (
        f'<p class="cite">{html.escape(doc["path"])}</p>'
        '<p><a href="/summary">Back to the summaries</a></p>'
        f"{error}"
    )
    if summary is not None:
        body += f'<div class="card"><p>{html.escape(summary)}</p></div>'
    body += _refresh_form(doc)
    return html.page(request, f"Summary: {doc['title']}", body)


def handle(request):
    refresh = request.method == "POST"
    doc_id = (request.form if refresh else request.query).get("id")
    if doc_id is None:
        return list_page(request)
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None:
        body = f'<p class="error">{NOT_FOUND}.</p><p><a href="/summary">Back to the summaries</a></p>'
        return html.page(request, NOT_FOUND, body, status=404)
    return summary_page(request, doc, refresh)
