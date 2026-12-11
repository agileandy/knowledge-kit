"""Card C18 saved-searches: the Saved searches page. See BACKLOG.md."""

from kit import html
from kit.app import Response
from kit.core import saved_searches

TITLE = "Saved searches"
ORDER = 22

FORM = (
    '<form method="post" action="/saved-searches"><input type="hidden" name="action" value="save">'
    '<input type="text" name="name" placeholder="Name" autofocus> '
    '<input type="text" name="q" placeholder="Query"> '
    '<button type="submit">Save</button></form>'
)


def search_html(search: dict) -> str:
    url = saved_searches.search_url(search["query"])
    return (
        '<div class="card">'
        f'<a href="{html.escape(url)}"><strong>{html.escape(search["name"])}</strong></a> '
        f'<span class="cite">{html.escape(search["query"])}</span>'
        '<form method="post" action="/saved-searches"><input type="hidden" name="action" value="delete">'
        f'<input type="hidden" name="name" value="{html.escape(search["name"])}">'
        '<button type="submit">Delete</button></form>'
        "</div>"
    )


def show(request, message: str = "") -> Response:
    items = "".join(search_html(s) for s in saved_searches.all_searches(request.config.data_dir))
    if not items:
        items = "<p>No saved searches.</p>"
    return html.page(request, TITLE, FORM + message + items)


def error(text: str) -> str:
    return f'<p class="error">{html.escape(text)}</p>'


def handle(request):
    if request.method != "POST":
        return show(request)

    data_dir = request.config.data_dir
    name = request.form.get("name", "").strip()
    if request.form.get("action", "") == "delete":
        if not saved_searches.delete(data_dir, name):
            return show(request, error("This saved search does not exist."))
        return show(request)

    query = request.form.get("q", "").strip()
    if not name or not query:
        return show(request, error("Type a name and a query."))
    if saved_searches.save(data_dir, name, query):
        return show(request, f"<p>The new query replaced the old query for &quot;{html.escape(name)}&quot;.</p>")
    return show(request)
