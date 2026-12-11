"""Card C21 duplicates: the Duplicates page. See BACKLOG.md.

/duplicates   the pairs of passages from different documents that are almost the same, with both citations
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import duplicates as core
from kit.core import library
from kit.core.search import citation_text

TITLE = "Duplicates"
ORDER = 40


def _passage(side: dict) -> str:
    passage_id = quote(f"{side['doc_id']}:{side['index']}")
    link = f'<a href="/passage?id={html.escape(passage_id)}">{html.escape(citation_text(side))}</a>'
    return f'<p class="cite">{link}</p><p>{html.escape(side["passage"])}</p>'


def handle(request):
    documents = library.list_all(request.config.data_dir)
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    pairs = core.duplicates(documents)
    if not pairs:
        return html.page(request, TITLE, "<p>No duplicates. No two passages from different documents are almost the same.</p>")
    intro = (
        f"<p>{len(pairs)} pairs of passages from different documents are almost the same "
        f"(similarity of {core.THRESHOLD} or more).</p>"
    )
    cards = "".join(
        f'<div class="card"><p class="cite">similarity {pair["score"]:.2f}</p>'
        f"{_passage(pair['first'])}{_passage(pair['second'])}</div>"
        for pair in pairs
    )
    return html.page(request, TITLE, intro + cards)
