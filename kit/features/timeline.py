"""Card C47 timeline: the dates in the library in time order. See BACKLOG.md.

/timeline    each YYYY-MM-DD date in the documents, oldest first, with the document title and the line.
"""

from __future__ import annotations

import datetime
import re

from kit import html
from kit.core import library
from kit.features.library import read_text

TITLE = "Timeline"
ORDER = 40

DATE = re.compile(r"(?<!\d)(\d{4})-(\d{2})-(\d{2})(?!\d)")


def _is_real(year: str, month: str, day: str) -> bool:
    try:
        datetime.date(int(year), int(month), int(day))
    except ValueError:
        return False
    return True


def dates(text: str) -> list[tuple[str, str]]:
    """Each real date as (date, line), in document order. The same date on one line is found one time."""
    found = []
    for line in text.splitlines():
        seen = set()
        for match in DATE.finditer(line):
            date = match.group(0)
            if date not in seen and _is_real(*match.groups()):
                seen.add(date)
                found.append((date, line.strip()))
    return found


def handle(request):
    rows = []
    errors = []
    for doc in library.list_all(request.config.data_dir):
        try:
            text = read_text(request.config.library_dir, doc["path"])
        except OSError as error:
            errors.append(f'<p class="error">{html.escape(doc["title"])}: {html.escape(str(error))}</p>')
            continue
        rows.extend((date, doc["title"].lower(), index, doc["title"], line)
                    for index, (date, line) in enumerate(dates(text)))
    body = "".join(errors)
    if not rows:
        return html.page(request, TITLE, body + "<p>No dates.</p>")
    rows.sort(key=lambda row: row[:3])
    table = "".join(
        f"<tr><td>{date}</td><td>{html.escape(title)}</td><td>{html.escape(line)}</td></tr>"
        for date, _, _, title, line in rows
    )
    return html.page(
        request,
        TITLE,
        body + f'<table class="timeline"><tr><th>Date</th><th>Document</th><th>Line</th></tr>{table}</table>',
    )
