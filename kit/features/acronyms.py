"""Card C49 acronyms: each acronym in the library, its long form and its count. See BACKLOG.md.

An acronym is a word of 2 to 6 capital letters. A long form is the words just before the acronym
in brackets, on the same line, whose first letters give the acronym. Small words such as "of" can
be between them: "Bureau of Labor Statistics (BLS)".
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Acronyms"
ORDER = 40

ACRONYM = re.compile(r"\b[A-Z]{2,6}\b")
BRACKETED = re.compile(r"\(([A-Z]{2,6})\)")
WORD = re.compile(r"[A-Za-z]+")
SMALL_WORDS = {"a", "an", "and", "the", "of", "for", "to", "in", "on", "at", "by", "with", "or"}


def count_acronyms(texts: list[str]) -> dict[str, int]:
    """The number of times each acronym occurs in the texts."""
    return dict(Counter(match for text in texts for match in ACRONYM.findall(text)))


def _long_form(before: str, acronym: str) -> str | None:
    """The long form at the end of `before`, or None. Walk back one word at a time and match the letters."""
    words = list(WORD.finditer(before))
    letters = acronym.lower()
    index = len(letters) - 1
    first = last = None
    for word in reversed(words):
        if word.group()[0].lower() == letters[index]:
            last = last or word
            first = word
            index -= 1
            if index < 0:
                return before[first.start():last.end()]
        elif last is not None and word.group().lower() in SMALL_WORDS:
            continue
        else:
            return None
    return None


def long_forms(texts: list[str]) -> dict[str, str]:
    """The first long form found for each acronym."""
    found: dict[str, str] = {}
    for text in texts:
        for match in BRACKETED.finditer(text):
            acronym = match.group(1)
            if acronym in found:
                continue
            line_start = text.rfind("\n", 0, match.start()) + 1
            form = _long_form(text[line_start:match.start()], acronym)
            if form:
                found[acronym] = form
    return found


def acronym_rows(texts: list[str]) -> list[tuple[str, str | None, int]]:
    """One row for each acronym, sorted from A to Z: (acronym, long form or None, count)."""
    counts = count_acronyms(texts)
    forms = long_forms(texts)
    return [(acronym, forms.get(acronym), counts[acronym]) for acronym in sorted(counts)]


def _read(library_dir, relative_path: str) -> str:
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise FileNotFoundError(f"File not found: {relative_path}")
    return path.read_text(encoding="utf-8", errors="replace")


def _row_html(acronym: str, form: str | None, count: int) -> str:
    shown = html.escape(form) if form else "Not defined"
    return f"<tr><td>{html.escape(acronym)}</td>\n<td>{shown}</td>\n<td>{count}</td></tr>"


def handle(request):
    documents = library.list_all(request.config.data_dir)
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    texts, errors = [], []
    for doc in documents:
        try:
            texts.append(_read(request.config.library_dir, doc["path"]))
        except OSError as error:
            errors.append(str(error))
    notice = "".join(f'<p class="error">{html.escape(error)}</p>' for error in errors)
    rows = acronym_rows(texts)
    if not rows:
        return html.page(request, TITLE, notice + "<p>No acronyms.</p>")
    table = "\n".join(_row_html(*row) for row in rows)
    body = (
        f"{notice}<table><thead><tr><th>Acronym</th><th>Long form</th><th>Count</th></tr></thead>"
        f"<tbody>\n{table}\n</tbody></table>"
    )
    return html.page(request, TITLE, body)
