"""Card C42 reading-time: how long each document takes to read. See BACKLOG.md.

/reading-time   each document with its word count and reading time, longest first,
                and the total reading time of the library in hours and minutes.

Word counts come from the document text, not from the passages, because neighbouring passages share words.
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library
from kit.features.library import read_text
from kit.features.stats import words

TITLE = "Reading time"
ORDER = 42

WORDS_PER_MINUTE = 200


def minutes(word_count: int) -> int:
    """The reading time in whole minutes, rounded up. The minimum is 1 minute."""
    return max(1, -(-word_count // WORDS_PER_MINUTE))


def hours_and_minutes(total: int) -> str:
    """A number of minutes as hours and minutes, for example "2 h 5 min"."""
    hours, rest = divmod(total, 60)
    return f"{hours} h {rest} min"


def _table(sized: list[tuple[dict, int]]) -> str:
    ordered = sorted(sized, key=lambda item: (-item[1], item[0]["title"].lower()))
    rows = "".join(
        f'<tr><td><a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a></td>'
        f"<td>{count}</td><td>{minutes(count)} min</td></tr>"
        for doc, count in ordered
    )
    return f'<table id="documents"><tr><th>Title</th><th>Words</th><th>Reading time</th></tr>{rows}</table>'


def handle(request):
    documents = library.list_all(request.config.data_dir)
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")

    sized, errors = [], []
    for doc in documents:
        try:
            text = read_text(request.config.library_dir, doc["path"])
        except OSError as error:
            errors.append(f'<p class="error">{html.escape(doc["path"])}: {html.escape(str(error))}</p>')
            continue
        sized.append((doc, len(words(text))))

    total = sum(minutes(count) for _, count in sized)
    body = (
        "".join(errors)
        + f'<div class="card"><p id="total">Total reading time: {hours_and_minutes(total)}</p></div>'
        + f'<div class="card">{_table(sized)}</div>'
    )
    return html.page(request, TITLE, body)
