"""Card C48 quotes: each markdown block quote in the library, with its source. See BACKLOG.md.

A block quote is one or more lines in sequence that start with "> ". A line of only ">" is a blank line
in the quote. Lines in fenced code blocks are not quotes.
"""

from __future__ import annotations

import re

from kit import html
from kit.core import library
from kit.features.library import read_text

TITLE = "Quotes"
ORDER = 40

HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
MARKER = "> "


def _quote_line(line: str) -> str | None:
    """The text of a quote line without the marker, or None if the line is not a quote line."""
    if line.startswith(MARKER):
        return line[len(MARKER):]
    if line.rstrip() == ">":
        return ""
    return None


def quotes(text: str) -> list[tuple[str | None, str]]:
    """Each block quote as (heading above it or None, quote text), in document order."""
    found = []
    heading = None
    block: list[str] = []
    in_code = False

    def close():
        if block:
            found.append((heading, "\n".join(block).strip("\n")))
            block.clear()

    for line in text.splitlines():
        if FENCE.match(line):
            close()
            in_code = not in_code
            continue
        if in_code:
            continue
        part = _quote_line(line)
        if part is not None:
            block.append(part)
            continue
        close()
        match = HEADING.match(line.strip())
        if match:
            heading = match.group(2)
    close()
    return [(head, body) for head, body in found if body]


def _quote_html(title: str, heading: str | None, text: str) -> str:
    source = html.escape(title)
    if heading:
        source += f" — {html.escape(heading)}"
    lines = "<br>".join(html.escape(line) for line in text.split("\n"))
    return f'<blockquote class="card">{lines}<p class="cite">{source}</p></blockquote>'


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    items, errors = [], []
    for doc in documents:
        try:
            text = read_text(request.config.library_dir, doc["path"])
        except OSError as error:
            errors.append(str(error))
            continue
        items.extend(_quote_html(doc["title"], heading, body) for heading, body in quotes(text))
    notice = "".join(f'<p class="error">{html.escape(error)}</p>' for error in errors)
    if not items:
        return html.page(request, TITLE, notice + "<p>No quotes.</p>")
    return html.page(request, TITLE, notice + "".join(items))
