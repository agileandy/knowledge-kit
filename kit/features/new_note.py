"""Card C13 new-note: write a short note in the app and put it in the library. See BACKLOG.md.

The app saves the note as library/notes/<title-slug>.md, then adds that file with the core library
functions. If the file name exists, the app adds a number (-2, -3, ...). It never writes over a file.
"""

from __future__ import annotations

import re
from pathlib import Path

from kit import html
from kit.core import library

TITLE = "New note"
ORDER = 16

FOLDER = "notes"
MAX_SLUG = 60


def slugify(title: str) -> str:
    """Lower case letters and digits, with hyphens between words. A title with no letters gives "note"."""
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:MAX_SLUG].strip("-")
    return slug or "note"


def _write_new_file(folder: Path, slug: str, content: str) -> Path:
    """Write the content to <slug>.md, or <slug>-N.md if that name exists. Mode "x" never writes over a file."""
    folder.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        name = f"{slug}.md" if number == 1 else f"{slug}-{number}.md"
        path = folder / name
        try:
            with path.open("x", encoding="utf-8") as file:
                file.write(content)
        except FileExistsError:
            number += 1
            continue
        return path


def save_note(title: str, text: str, config) -> dict:
    """Save the note in the library folder and add it to the library. Return the document.

    Raise ValueError if the title or the text is empty. Then nothing changes.
    """
    title = " ".join(title.split())
    text = text.strip()
    if not title:
        raise ValueError("Type a title")
    if not text:
        raise ValueError("Type the text of the note")

    library_dir = Path(config.library_dir)
    path = _write_new_file(library_dir / FOLDER, slugify(title), f"# {title}\n\n{text}\n")
    document = library.read_document(path, library_dir)
    library.add(config.data_dir, document)
    return document


def form(title: str = "", text: str = "") -> str:
    return (
        '<form method="post" action="/new-note">'
        f'<p><input type="text" name="title" value="{html.escape(title)}" placeholder="Title" autofocus></p>'
        f'<p><textarea name="text" rows="10" placeholder="Text">{html.escape(text)}</textarea></p>'
        '<button type="submit">Save</button></form>'
    )


def handle(request):
    if request.method != "POST":
        return html.page(request, TITLE, "<p>Write a short note. The app adds it to your library.</p>" + form())

    title = request.form.get("title", "")
    text = request.form.get("text", "")
    try:
        document = save_note(title, text, request.config)
    except (ValueError, OSError) as error:
        body = f'<p class="error">{html.escape(str(error))}</p>' + form(title, text)
        return html.page(request, TITLE, body)
    body = (
        f'<div class="card"><p>Saved <strong>{html.escape(document["title"])}</strong> '
        f'with {len(document["passages"])} passages.</p>'
        f'<p class="cite">{html.escape(document["path"])}</p></div>' + form()
    )
    return html.page(request, TITLE, body)
