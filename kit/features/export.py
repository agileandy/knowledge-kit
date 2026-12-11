"""Card C22 export: the Export page. See BACKLOG.md.

/export              the number of documents, an Export link, and an error for each file it cannot read
/export?download=1   the zip file (see kit/core/export.py)
"""

from __future__ import annotations

from kit import html
from kit.app import Response
from kit.core import export, library

TITLE = "Export"
ORDER = 80

FILENAME = "knowledge-kit-library.zip"


def download(request) -> Response:
    body, _missing = export.build_zip(request.config.library_dir, request.config.data_dir)
    return Response(
        body=body,
        content_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{FILENAME}"'},
    )


def show(request) -> Response:
    documents = library.list_all(request.config.data_dir)
    if not documents:
        body = "<p>The library is empty.</p>"
    else:
        body = f"<p>{len(documents)} documents in your library.</p>"
    errors = "".join(
        f'<p class="error">Not in the export. The file is missing: {html.escape(path)}</p>'
        for path in export.missing_documents(request.config.library_dir, request.config.data_dir)
    )
    body += (
        errors
        + '<div class="card"><p><a href="/export?download=1">Export</a> downloads a zip file. '
        "It has each document as a markdown file, and <code>library.json</code>.</p></div>"
    )
    return html.page(request, TITLE, body)


def handle(request):
    if request.query.get("download"):
        return download(request)
    return show(request)
