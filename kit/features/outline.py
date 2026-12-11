"""Card C12 outline: the markdown headings of a document as a tree. See BACKLOG.md.

/outline            the list of documents
/outline?id=<id>    the outline of one document. Each level has more indent than the level above it.
"""

from __future__ import annotations

import re
from urllib.parse import quote

from kit import html
from kit.core import library
from kit.features.library import read_text

TITLE = "Outline"
ORDER = 40

NOT_FOUND = "Document not found"
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
INDENT_EM = 1.5


def headings(text: str) -> list[tuple[int, str]]:
    """Each markdown heading as (level, text), in document order. Lines in fenced code blocks are not headings."""
    found = []
    in_code = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        match = HEADING.match(line.strip())
        if match:
            found.append((len(match.group(1)), match.group(2)))
    return found


def _tree(items: list[tuple[int, str]]) -> str:
    rows = "".join(
        f'<li class="level-{level}" style="margin-left:{(level - 1) * INDENT_EM}em">{html.escape(text)}</li>'
        for level, text in items
    )
    return f'<ul class="outline" style="list-style:none;padding-left:0">{rows}</ul>'


def list_page(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    rows = "".join(
        f'<li><a href="/outline?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a></li>'
        for doc in documents
    )
    return html.page(request, TITLE, f"<p>Select a document to see its outline.</p><ul>{rows}</ul>")


def outline_page(request, doc_id: str):
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None:
        return html.page(request, NOT_FOUND, f"<p>{NOT_FOUND}.</p>", status=404)
    header = (
        f'<p class="cite">{html.escape(doc["path"])}</p>'
        '<p><a href="/outline">Back to the outlines</a></p>'
    )
    title = f"Outline: {doc['title']}"
    try:
        text = read_text(request.config.library_dir, doc["path"])
    except OSError as error:
        return html.page(request, title, header + f'<p class="error">{html.escape(str(error))}</p>')
    items = headings(text)
    if not items:
        return html.page(request, title, header + "<p>No headings.</p>")
    return html.page(request, title, header + _tree(items))


def handle(request):
    if "id" in request.query:
        return outline_page(request, request.query["id"])
    return list_page(request)
