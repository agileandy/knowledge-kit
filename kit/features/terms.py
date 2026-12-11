"""Card C15 terms: the 50 most frequent words in the library, as links to search. See BACKLOG.md.

The words come from the document text, not from the passages, because neighbouring passages share words.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from urllib.parse import quote

from kit import html
from kit.core import library
from kit.core.search import tokens

TITLE = "Terms"
ORDER = 40

MAX_TERMS = 50
SIZES = 5
FONT_SIZE = {1: "0.8rem", 2: "1rem", 3: "1.3rem", 4: "1.7rem", 5: "2.2rem"}


def top_terms(texts: list[str], limit: int = MAX_TERMS) -> list[tuple[str, int]]:
    """The most frequent words, highest count first. Common words and words of digits only are not counted."""
    counts = Counter(word for text in texts for word in tokens(text) if not word.isdigit())
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]


def font_sizes(terms: list[tuple[str, int]]) -> dict[str, int]:
    """A size from 1 to 5 for each word. The size is linear in the count, from the lowest to the highest count."""
    if not terms:
        return {}
    low = min(count for _, count in terms)
    high = max(count for _, count in terms)
    if high == low:
        return {word: SIZES for word, _ in terms}
    return {word: 1 + round((SIZES - 1) * (count - low) / (high - low)) for word, count in terms}


def _read(library_dir, relative_path: str) -> str:
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise FileNotFoundError(f"File not found: {relative_path}")
    return path.read_text(encoding="utf-8", errors="replace")


def _term_html(word: str, size: int) -> str:
    return (
        f'<span class="size-{size}" style="font-size:{FONT_SIZE[size]};margin-right:0.6rem">'
        f'<a href="/search?q={html.escape(quote(word))}">{html.escape(word)}</a></span> '
    )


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
    terms = top_terms(texts)
    if not terms:
        return html.page(request, TITLE, notice + "<p>No terms.</p>")
    sizes = font_sizes(terms)
    cloud = "".join(_term_html(word, sizes[word]) for word, _ in terms)
    body = f'{notice}<p>The {len(terms)} most frequent words.</p><div class="card">{cloud}</div>'
    return html.page(request, TITLE, body)
