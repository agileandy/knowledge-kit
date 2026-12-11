"""Card C11 passage: one passage in its context. See BACKLOG.md.

/passage?id=<doc_id>:<index>   the passage, its citation, and the passages before and after it.
The page is not in the menu, because it needs a passage id.
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library
from kit.core.search import citation_text

TITLE = "Passage"
MENU = False

NOT_FOUND = "Passage not found"


def passage_id(doc_id: str, index: int) -> str:
    """The id of a passage: the document id and the passage index, for example "abc123:2"."""
    return f"{doc_id}:{index}"


def parse_id(value: str) -> tuple[str, int] | None:
    """Return (doc_id, index) from a passage id, or None if the id is not valid."""
    doc_id, sep, index = value.rpartition(":")
    if not sep or not doc_id or not index.isdigit():
        return None
    return doc_id, int(index)


def _citation(doc: dict, index: int) -> str:
    citations = doc.get("citations") or []
    citation = citations[index] if index < len(citations) else {}
    return citation_text({"title": doc["title"], "section": citation.get("section", ""), "line": citation.get("line")})


def _neighbour(doc: dict, index: int, label: str) -> str:
    passages = doc["passages"]
    if not 0 <= index < len(passages):
        return f'<p class="cite">No passage {label.lower()}.</p>'
    link = f'<a href="/passage?id={html.escape(quote(passage_id(doc["id"], index)))}">{label}</a>'
    return f'<div class="card"><p class="cite">{link}</p><p>{html.escape(passages[index])}</p></div>'


def not_found(request):
    return html.page(request, NOT_FOUND, f"<p>{NOT_FOUND}.</p>", status=404)


def handle(request):
    parsed = parse_id(request.query.get("id", "").strip())
    if parsed is None:
        return not_found(request)
    doc_id, index = parsed
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None or index >= len(doc.get("passages", [])):
        return not_found(request)
    body = (
        f'<p class="cite">{html.escape(_citation(doc, index))}</p>'
        f'<p><a href="/library?id={html.escape(quote(doc["id"]))}">Open the full document</a></p>'
        + _neighbour(doc, index - 1, "Before")
        + f'<div class="card"><p><strong>{html.escape(doc["passages"][index])}</strong></p></div>'
        + _neighbour(doc, index + 1, "After")
    )
    return html.page(request, TITLE, body)
