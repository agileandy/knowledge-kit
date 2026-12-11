"""Card C02 ingest: read the library folder into the library. See BACKLOG.md."""

from kit import html
from kit.core import library

TITLE = "Ingest"
ORDER = 10

FORM = '<form method="post" action="/ingest"><button type="submit">Ingest</button></form>'


def handle(request):
    config = request.config
    if request.method != "POST":
        body = f"<p>Read each .md and .txt file in {html.escape(str(config.library_dir))}.</p>{FORM}"
        return html.page(request, "Ingest", body)

    read = library.ingest(config.library_dir, config.data_dir)
    documents = library.list_all(config.data_dir)
    items = "".join(
        f'<li>{html.escape(doc["title"])} <span class="cite">{html.escape(doc["path"])}</span></li>'
        for doc in sorted(documents, key=lambda doc: doc["title"].lower())
    )
    body = (
        f'<div class="card"><p>Read {read} files. '
        f"<strong>{len(documents)} documents</strong> in your library.</p></div>"
        f"<ul>{items}</ul>{FORM}"
    )
    return html.page(request, "Ingest", body)
