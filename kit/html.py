"""HTML helpers. Escape all text from documents and from the AI before you show it."""

from __future__ import annotations

from html import escape

__all__ = ["escape", "layout", "page"]

STYLE = """
body { font-family: system-ui, sans-serif; margin: 0; color: #1d2433; background: #f6f7fb; }
nav { background: #1d2433; padding: 0.6rem 1rem; }
nav a { color: #dfe6ff; margin-right: 1rem; text-decoration: none; }
nav a:hover { text-decoration: underline; }
main { max-width: 52rem; margin: 1.5rem auto; padding: 0 1rem; }
.card { background: #fff; border-radius: 8px; padding: 1rem; margin: 0.8rem 0; box-shadow: 0 1px 2px #0002; }
.cite { color: #5b6478; font-size: 0.9rem; }
.error { background: #ffe9e9; border-left: 4px solid #d33; padding: 0.8rem; }
input[type=text], textarea { width: 100%; padding: 0.5rem; box-sizing: border-box; }
button { padding: 0.5rem 1rem; }
"""


def layout(title: str, body: str, menu: list[tuple[str, str]]) -> str:
    """Return a full HTML page. `body` is HTML. `title` and the menu labels are text."""
    links = "".join(f'<a href="{escape(href)}">{escape(label)}</a>' for href, label in menu)
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>{escape(title)} - Knowledge Kit</title><style>{STYLE}</style></head>"
        f'<body><nav><a href="/"><strong>Knowledge Kit</strong></a>{links}</nav>'
        f"<main><h1>{escape(title)}</h1>{body}</main></body></html>"
    )


def page(request, title: str, body: str, status: int = 200):
    """Return a Response with the full page layout and the app menu."""
    from kit.app import Response

    return Response(body=layout(title, body, request.menu), status=status)
