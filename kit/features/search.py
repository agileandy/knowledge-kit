"""Card C03 search: the search page."""

from kit import html
from kit.core import library
from kit.core import search as core_search

TITLE = "Search"
ORDER = 20


def result_card(result: dict) -> str:
    cite = library.citation(result["title"], result["section"], result["line"])
    return (
        '<div class="card">'
        f"<strong>{html.escape(cite)}</strong> "
        f'<span class="cite">score {result["score"]:.2f}</span>'
        f"<p>{html.escape(result['text'])}</p></div>"
    )


def handle(request):
    query = request.query.get("q", "").strip()
    form = (
        '<form method="get" action="/search">'
        f'<input type="text" name="q" value="{html.escape(query)}" placeholder="Search your library">'
        "</form>"
    )
    if not query:
        return html.page(request, "Search", form + "<p>Type a query.</p>")
    results = core_search.search(request.config.data_dir, query)
    if not results:
        return html.page(request, "Search", form + "<p>No results.</p>")
    return html.page(request, "Search", form + "".join(result_card(result) for result in results))
