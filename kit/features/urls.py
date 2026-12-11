"""Card C44 urls: the web links in the library, grouped by document. See BACKLOG.md.

The page reads the document text. It does not open the addresses.
"""

from __future__ import annotations

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Links"
ORDER = 40

# A markdown link [text](address "optional title"), or a bare address. One pattern keeps the text order.
_LINK = re.compile(
    r'\[(?P<text>[^\]\n]*)\]\((?P<md>https?://[^\s)]+)(?:\s+"[^"\n]*")?\)'
    r"|(?P<bare>https?://[^\s<>\"'\[\]()]+)"
)
_TRAILING = ".,;:!?"


def find_links(text: str) -> list[tuple[str, str, int]]:
    """Each http or https address as (address, link text, count), in order of first occurrence.

    The link text is the text of the first markdown link to the address, or "" for a bare address.
    """
    found: dict[str, list] = {}
    for match in _LINK.finditer(text):
        if match.group("md"):
            address, label = match.group("md"), match.group("text").strip()
        else:
            address, label = match.group("bare").rstrip(_TRAILING), ""
        if address.endswith("://"):
            continue
        entry = found.setdefault(address, ["", 0])
        entry[1] += 1
        if label and not entry[0]:
            entry[0] = label
    return [(address, label, count) for address, (label, count) in found.items()]


def _read(library_dir, relative_path: str) -> str:
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise FileNotFoundError(f"File not found: {relative_path}")
    return path.read_text(encoding="utf-8", errors="replace")


def _link_html(address: str, label: str, count: int) -> str:
    target = html.escape(address)
    link = f'<a href="{target}" rel="noopener noreferrer">{target}</a>'
    text = f"{html.escape(label)} — {link}" if label else link
    times = f' <span class="cite">({count} times)</span>' if count > 1 else ""
    return f"<li>{text}{times}</li>"


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    groups, errors = [], []
    for doc in documents:
        try:
            links = find_links(_read(request.config.library_dir, doc["path"]))
        except OSError as error:
            errors.append(str(error))
            continue
        if links:
            items = "".join(_link_html(*link) for link in links)
            groups.append(f'<div class="card"><h2>{html.escape(doc["title"])}</h2><ul>{items}</ul></div>')
    notice = "".join(f'<p class="error">{html.escape(error)}</p>' for error in errors)
    if not groups:
        return html.page(request, TITLE, notice + "<p>No links.</p>")
    return html.page(request, TITLE, notice + "".join(groups))
