"""Card C06 import-url: add a web page to the library from its address."""

from __future__ import annotations

from html.parser import HTMLParser
from urllib.request import Request as WebRequest
from urllib.request import urlopen

from kit import html
from kit.core import library

TITLE = "Import"
ORDER = 15

SKIP_TAGS = {"script", "style", "noscript", "template", "svg"}
BLOCK_TAGS = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "pre"}


class _TextParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.parts: list[str] = []
        self._skip = 0
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self.parts.append(data)


def page_to_document(url: str, page_html: str) -> dict:
    """Make a library document from the HTML of a web page."""
    parser = _TextParser()
    parser.feed(page_html)
    lines = (" ".join(line.split()) for line in "".join(parser.parts).splitlines())
    text = "\n".join(line for line in lines if line)
    return library.make_document(url, " ".join(parser.title.split()) or url, text)


def fetch(url: str, timeout: float = 15) -> str:
    """Load a web page. Tests replace this function, so that they do not use the network."""
    request = WebRequest(url, headers={"User-Agent": "KnowledgeKit/0.1"})
    with urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read(5_000_000).decode(charset, "replace")


FORM = (
    '<form method="post" action="/import-url">'
    '<input type="text" name="url" placeholder="https://..."><p><button>Add</button></p></form>'
)


def handle(request):
    url = request.form.get("url", "").strip()
    if request.method != "POST" or not url:
        return html.page(request, "Import", FORM)
    if not url.startswith(("http://", "https://")):
        message = "Use an address that starts with http:// or https://"
        return html.page(request, "Import", FORM + f'<p class="error">{message}</p>')
    try:
        document = page_to_document(url, fetch(url))
    except (OSError, ValueError) as error:
        message = f"The page did not load: {error}"
        return html.page(request, "Import", FORM + f'<p class="error">{html.escape(message)}</p>')
    if not document["passages"]:
        return html.page(request, "Import", FORM + '<p class="error">The page has no text.</p>')
    library.add(request.config.data_dir, document)
    added = f"Added {html.escape(document['title'])} ({len(document['passages'])} passages)."
    return html.page(request, "Import", FORM + f'<div class="card"><p>{added}</p></div>')
