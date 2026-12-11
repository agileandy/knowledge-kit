"""Card C45 todos: all the open tasks in the library on one page. See BACKLOG.md.

/todos   each line that starts with "- [ ]", or that contains "TODO:", grouped by document title.
         A line that starts with "- [x]" is a done task and does not show.
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library
from kit.features.library import read_text

TITLE = "Todos"
ORDER = 40

NO_TASKS = "No open tasks"
OPEN = "- [ ]"
DONE = ("- [x]", "- [X]")
MARKER = "TODO:"


def open_tasks(text: str) -> list[str]:
    """Each open task line in the text, without leading and trailing spaces, in document order."""
    found = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(DONE):
            continue
        if stripped.startswith(OPEN) or MARKER in stripped:
            found.append(stripped)
    return found


def _group(doc: dict, tasks: list[str]) -> str:
    rows = "".join(f"<li>{html.escape(task)}</li>" for task in tasks)
    link = f'<a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a>'
    return f'<div class="card"><h2>{link} (<span class="count">{len(tasks)}</span>)</h2><ul>{rows}</ul></div>'


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    groups, errors = [], []
    for doc in documents:
        try:
            text = read_text(request.config.library_dir, doc["path"])
        except OSError as error:
            errors.append(f'<p class="error">{html.escape(doc["path"])}: {html.escape(str(error))}</p>')
            continue
        tasks = open_tasks(text)
        if tasks:
            groups.append(_group(doc, tasks))
    if not groups:
        return html.page(request, TITLE, "".join(errors) + f"<p>{NO_TASKS}.</p>")
    return html.page(request, TITLE, "".join(errors) + "".join(groups))
