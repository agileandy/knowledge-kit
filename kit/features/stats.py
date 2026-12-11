"""Card C10 stats: how large the library is and what it is about. See BACKLOG.md.

/stats   the number of documents, passages and words, the average words in a passage,
         the 10 largest documents by word count, and the 20 most frequent words.

Word counts come from the document text, not from the passages, because neighbouring passages share words.
"""

from __future__ import annotations

import re
from collections import Counter
from urllib.parse import quote

from kit import html
from kit.core import library
from kit.core.search import STOP_WORDS
from kit.features.library import read_text

TITLE = "Stats"
ORDER = 40

LARGEST = 10
FREQUENT = 20

# A word is a run of letters or digits. Unicode letters count; "_" does not.
WORD = re.compile(r"[^\W_]+")


def words(text: str) -> list[str]:
    """The words of a text, as they are in the text."""
    return WORD.findall(text)


def frequent_words(texts: list[str], limit: int = FREQUENT) -> list[tuple[str, int]]:
    """The most frequent words in lower case, without common words. Ties are in alphabetical order."""
    counts = Counter(word for text in texts for word in words(text.lower()) if word not in STOP_WORDS)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]


def _row(label: str, key: str, value) -> str:
    return f'<tr><th>{html.escape(label)}</th><td id="{key}">{html.escape(str(value))}</td></tr>'


def _largest_table(sized: list[tuple[dict, int]]) -> str:
    largest = sorted(sized, key=lambda item: (-item[1], item[0]["title"].lower()))[:LARGEST]
    rows = "".join(
        f'<tr><td><a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a></td>'
        f"<td>{count}</td></tr>"
        for doc, count in largest
    )
    return f'<table id="largest"><tr><th>Title</th><th>Words</th></tr>{rows}</table>'


def _frequent_table(texts: list[str]) -> str:
    rows = "".join(
        f"<tr><td>{html.escape(word)}</td><td>{count}</td></tr>" for word, count in frequent_words(texts)
    )
    return f'<table id="frequent"><tr><th>Word</th><th>Count</th></tr>{rows}</table>'


def handle(request):
    documents = library.list_all(request.config.data_dir)
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")

    texts, sized, errors = [], [], []
    for doc in documents:
        try:
            text = read_text(request.config.library_dir, doc["path"])
        except OSError as error:
            errors.append(f'<p class="error">{html.escape(doc["path"])}: {html.escape(str(error))}</p>')
            continue
        texts.append(text)
        sized.append((doc, len(words(text))))

    passages = [passage for doc in documents for passage in doc.get("passages", [])]
    total_words = sum(count for _, count in sized)
    average = sum(len(words(passage)) for passage in passages) / len(passages) if passages else 0.0
    summary = (
        "<table>"
        + _row("Documents", "documents", len(documents))
        + _row("Passages", "passages", len(passages))
        + _row("Words", "words", total_words)
        + _row("Average words in a passage", "average", f"{average:.1f}")
        + "</table>"
    )
    body = (
        "".join(errors)
        + f'<div class="card">{summary}</div>'
        + f'<div class="card"><h2>The {LARGEST} largest documents</h2>{_largest_table(sized)}</div>'
        + f'<div class="card"><h2>The {FREQUENT} most frequent words</h2>{_frequent_table(texts)}</div>'
    )
    return html.page(request, TITLE, body)
