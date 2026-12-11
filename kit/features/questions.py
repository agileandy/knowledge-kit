"""Card C46 questions: the questions that the notes ask, grouped by document. See BACKLOG.md.

/questions    each sentence that ends with "?", grouped by document title
"""

from __future__ import annotations

import re

from kit import html
from kit.core import library
from kit.features.library import read_text

TITLE = "Questions"
ORDER = 40

NO_QUESTIONS = "No questions"
FENCE = re.compile(r"^\s*(```|~~~)")
# A sentence starts after ".", "!", "?" or a line break. A question is a sentence that ends with "?".
QUESTION = re.compile(r"[^.!?]*\?")
# Markdown markers at the start of a line (heading, list item, block quote) are not part of the sentence.
LINE_MARKER = re.compile(r"^\s*(?:#{1,6}\s+|>\s*|[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+)*")


def questions(text: str) -> list[str]:
    """Each question in the text, in document order, one time each. Lines in fenced code blocks are skipped."""
    found: list[str] = []
    seen: set[str] = set()
    in_code = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        line = LINE_MARKER.sub("", line, count=1)
        for match in QUESTION.finditer(line):
            sentence = " ".join(match.group(0).split())
            if sentence == "?" or sentence in seen:
                continue
            seen.add(sentence)
            found.append(sentence)
    return found


def _group(title: str, items: list[str]) -> str:
    rows = "".join(f"<li>{html.escape(item)}</li>" for item in items)
    return f"<h2>{html.escape(title)} ({len(items)})</h2><ul>{rows}</ul>"


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    parts = []
    for doc in documents:
        try:
            text = read_text(request.config.library_dir, doc["path"])
        except OSError as error:
            parts.append(f'<p class="error">{html.escape(doc["title"])}: {html.escape(str(error))}</p>')
            continue
        items = questions(text)
        if items:
            parts.append(_group(doc["title"], items))
    if not any(part.startswith("<h2>") for part in parts):
        parts.append(f"<p>{NO_QUESTIONS}.</p>")
    return html.page(request, TITLE, "".join(parts))
