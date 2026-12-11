"""Card C50 code-blocks: the fenced code blocks in the library, grouped by language. See BACKLOG.md."""

from __future__ import annotations

from pathlib import Path

from kit import html
from kit.core import library

TITLE = "Code blocks"
ORDER = 40

_FENCE = "```"
_NO_LANGUAGE = "text"


def find_blocks(text: str) -> list[tuple[str, str]]:
    """Each fenced code block as (language, code), in text order.

    The language is the first word after the opening fence, in lower case, or "text".
    A block with no closing fence is not a block.
    """
    blocks, language, lines = [], None, []
    for line in text.splitlines():
        stripped = line.strip()
        if language is None:
            if stripped.startswith(_FENCE) and _FENCE not in stripped[len(_FENCE):]:
                words = stripped[len(_FENCE):].split()
                language, lines = (words[0].lower() if words else _NO_LANGUAGE), []
        elif stripped == _FENCE:
            blocks.append((language, "\n".join(lines)))
            language = None
        else:
            lines.append(line)
    return blocks


def _read(library_dir, relative_path: str) -> str:
    root = Path(library_dir).resolve()
    path = (root / relative_path).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise FileNotFoundError(f"File not found: {relative_path}")
    return path.read_text(encoding="utf-8", errors="replace")


def handle(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    groups: dict[str, list[str]] = {}
    errors = []
    for doc in documents:
        try:
            blocks = find_blocks(_read(request.config.library_dir, doc["path"]))
        except OSError as error:
            errors.append(str(error))
            continue
        for language, code in blocks:
            groups.setdefault(language, []).append(
                f'<p class="cite">{html.escape(doc["title"])}</p><pre><code>{html.escape(code)}</code></pre>'
            )
    notice = "".join(f'<p class="error">{html.escape(error)}</p>' for error in errors)
    if not groups:
        return html.page(request, TITLE, notice + "<p>No code blocks.</p>")
    body = "".join(
        f'<div class="card"><h2>{html.escape(language)}</h2>{"".join(items)}</div>'
        for language, items in sorted(groups.items())
    )
    return html.page(request, TITLE, notice + body)
