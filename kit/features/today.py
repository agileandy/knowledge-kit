"""Card C14 today: one passage from the library each day. See BACKLOG.md.

The date is the seed of a random choice. The passage is the same for all of one day.
Two days in a row do not show neighbouring passages, because the choice is random, not sequential.
"""

from __future__ import annotations

import datetime
import random
from urllib.parse import quote

from kit import html
from kit.core import library

TITLE = "Today"
ORDER = 40

EMPTY = "The library is empty"


def current_date() -> datetime.date:
    """Today's local date. Tests replace this function to set the date."""
    return datetime.date.today()


def all_passages(data_dir) -> list[tuple[dict, int]]:
    """Each (document, passage index) in the library, in a stable order: by document id, then by index."""
    documents = sorted(library.list_all(data_dir), key=lambda doc: doc["id"])
    return [(doc, index) for doc in documents for index in range(len(doc.get("passages", [])))]


def pick(items: list, day: datetime.date):
    """One item for this day, with the date as the seed. Return None if there are no items."""
    if not items:
        return None
    return random.Random(day.isoformat()).choice(items)


def handle(request):
    day = current_date()
    try:
        choice = pick(all_passages(request.config.data_dir), day)
    except (OSError, ValueError, KeyError) as error:
        return html.page(request, TITLE, f'<p class="error">{html.escape(str(error))}</p>')
    if choice is None:
        return html.page(request, TITLE, f"<p>{EMPTY}.</p>")
    doc, index = choice
    link = f'<a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a>'
    body = (
        f'<p class="cite">{day.isoformat()}</p>'
        f'<div class="card"><p>{html.escape(doc["passages"][index])}</p>'
        f'<p class="cite">{link}</p></div>'
    )
    return html.page(request, TITLE, body)
