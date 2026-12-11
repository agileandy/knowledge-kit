"""Card C43 phrase: find each passage that contains an exact phrase. See BACKLOG.md.

The match ignores case and the number of spaces between words. It does not match a part of a word.
"""

from __future__ import annotations

import re

from kit import html
from kit.core import library

TITLE = "Phrase"
ORDER = 45


def pattern(phrase: str) -> re.Pattern | None:
    """A case-insensitive pattern for the phrase, or None if the phrase is empty."""
    words = phrase.split()
    if not words:
        return None
    body = r"\s+".join(re.escape(word) for word in words)
    return re.compile(rf"(?<!\w){body}(?!\w)", re.IGNORECASE)


def contains(text: str, phrase: str) -> bool:
    compiled = pattern(phrase)
    return bool(compiled and compiled.search(text))


def highlight(text: str, phrase: str) -> str:
    """The text as escaped HTML, with each match of the phrase in <strong>."""
    compiled = pattern(phrase)
    if compiled is None:
        return html.escape(text)
    parts, last = [], 0
    for match in compiled.finditer(text):
        parts.append(html.escape(text[last:match.start()]))
        parts.append(f"<strong>{html.escape(match.group())}</strong>")
        last = match.end()
    parts.append(html.escape(text[last:]))
    return "".join(parts)


def matches(documents: list[dict], phrase: str) -> list[dict]:
    """Each passage that contains the phrase: {"doc_id", "title", "index", "passage"}, in library order."""
    compiled = pattern(phrase)
    if compiled is None:
        return []
    return [
        {"doc_id": doc["id"], "title": doc["title"], "index": index, "passage": passage}
        for doc in documents
        for index, passage in enumerate(doc.get("passages", []))
        if compiled.search(passage)
    ]


def form(query: str) -> str:
    return (
        '<form method="get" action="/phrase">'
        f'<input type="text" name="q" value="{html.escape(query)}" placeholder="Exact phrase" autofocus> '
        '<button type="submit">Find</button></form>'
    )


def _match_html(match: dict, phrase: str) -> str:
    return (
        f'<div class="card"><strong>{html.escape(match["title"])}</strong>'
        f'<p>{highlight(match["passage"], phrase)}</p></div>'
    )


def handle(request):
    if "q" not in request.query:
        return html.page(request, TITLE, form("") + "<p>Type an exact phrase.</p>")
    query = request.query.get("q", "")
    if not query.strip():
        return html.page(request, TITLE, form("") + '<p class="error">Type a phrase.</p>')

    found = matches(library.list_all(request.config.data_dir), query)
    if not found:
        return html.page(request, TITLE, form(query) + "<p>No passages contain this phrase.</p>")

    count = f'{len(found)} {"match" if len(found) == 1 else "matches"}'
    body = form(query) + f"<p>{count}</p>" + "".join(_match_html(match, query) for match in found)
    return html.page(request, TITLE, body)
