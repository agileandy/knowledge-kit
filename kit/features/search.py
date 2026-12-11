"""Card C03 search: the Search page. See BACKLOG.md."""

from kit import html
from kit.core import library
from kit.core.search import search

TITLE = "Search"
ORDER = 20


def form(query: str) -> str:
    return (
        '<form method="get" action="/search">'
        f'<input type="text" name="q" value="{html.escape(query)}" placeholder="Search your library" autofocus> '
        '<button type="submit">Search</button></form>'
    )


def citation_text(result: dict) -> str:
    """Card C04: "Title > Section, line N". Leave out the parts that the result does not have."""
    text = result["title"]
    if result.get("section"):
        text += f' > {result["section"]}'
    if result.get("line") is not None:
        text += f', line {result["line"]}'
    return text


def result_html(result: dict) -> str:
    return (
        '<div class="card">'
        f'<strong>{html.escape(citation_text(result))}</strong> '
        f'<span class="cite">Score {result["score"]:.2f}</span>'
        f'<p>{html.escape(result["passage"])}</p></div>'
    )


def handle(request):
    query = request.query.get("q", "").strip()
    if not query:
        return html.page(request, "Search", form("") + "<p>Type a query.</p>")

    results = search(library.list_all(request.config.data_dir), query)
    if not results:
        return html.page(request, "Search", form(query) + "<p>No results.</p>")

    body = form(query) + "".join(result_html(result) for result in results)
    return html.page(request, "Search", body)
