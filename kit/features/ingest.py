"""Card C02 ingest: the page that puts the library folder into the library."""

from kit import html
from kit.core import library

TITLE = "Ingest"
ORDER = 10


def handle(request):
    config = request.config
    message = ""
    if request.method == "POST":
        read = library.ingest_folder(config.data_dir, config.library_dir)
        message = f'<div class="card"><p>Read {read} files.</p></div>'
    count = len(library.list_all(config.data_dir))
    body = (
        f"{message}<p>The library has <strong>{count} documents</strong>.</p>"
        f"<p>The folder is {html.escape(str(config.library_dir))}.</p>"
        '<form method="post" action="/ingest"><button>Ingest</button></form>'
    )
    return html.page(request, "Ingest", body)
