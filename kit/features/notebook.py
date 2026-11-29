"""Card C07 notebook: save useful answers and export them as markdown."""

from __future__ import annotations

import uuid
from datetime import datetime

from kit import html
from kit.app import Response
from kit.core import library, store
from kit.core.agent import AgentError
from kit.core.ask import ask

TITLE = "Notebook"
ORDER = 40
EMPTY = {"entries": []}


def _load(config) -> list[dict]:
    return store.load(config.data_dir, "notebook", EMPTY)["entries"]


def _save(config, entries: list[dict]) -> None:
    store.save(config.data_dir, "notebook", {"entries": entries})


def make_entry(result: dict) -> dict:
    citations = []
    for number in result["cited"]:
        passage = result["passages"][number - 1]
        cite = library.citation(passage["title"], passage["section"], passage["line"])
        citations.append({"number": number, "citation": cite, "text": passage["text"]})
    return {
        "id": uuid.uuid4().hex[:12],
        "question": result["question"],
        "answer": result["answer"],
        "citations": citations,
        "date": datetime.now().isoformat(timespec="seconds"),
    }


def to_markdown(entries: list[dict]) -> str:
    parts = ["# Notebook\n"]
    for entry in entries:
        parts.append(f"## {entry['question']}\n\n{entry['date']}\n\n{entry['answer']}\n")
        parts.extend(f"- [{c['number']}] {c['citation']}" for c in entry["citations"])
        parts.append("")
    return "\n".join(parts)


def entry_html(entry: dict) -> str:
    cites = "".join(f"<li>[{c['number']}] {html.escape(c['citation'])}</li>" for c in entry["citations"])
    return (
        f'<div class="card"><strong>{html.escape(entry["question"])}</strong> '
        f'<span class="cite">{html.escape(entry["date"])}</span>'
        f'<p>{html.escape(entry["answer"])}</p><ul class="cite">{cites}</ul>'
        '<form method="post" action="/notebook"><input type="hidden" name="action" value="delete">'
        f'<input type="hidden" name="id" value="{html.escape(entry["id"])}"><button>Delete</button></form></div>'
    )


FORM = (
    '<form method="post" action="/notebook"><input type="hidden" name="action" value="ask">'
    '<input type="text" name="question" placeholder="Ask, and save the answer"><p><button>Ask and save</button>'
    ' <a href="/notebook?export=1">Export</a></p></form>'
)


def handle(request):
    config = request.config
    entries = _load(config)
    if request.query.get("export"):
        headers = {"Content-Disposition": 'attachment; filename="notebook.md"'}
        return Response(body=to_markdown(entries), content_type="text/markdown; charset=utf-8", headers=headers)

    message = ""
    action = request.form.get("action") if request.method == "POST" else None
    if action == "ask" and request.form.get("question", "").strip():
        try:
            result = ask(config, request.form["question"].strip())
        except AgentError as error:
            message = f'<p class="error">{html.escape(str(error))}</p>'
        else:
            if result["answer"] is None:
                message = f"<p>{html.escape(result['message'])}</p>"
            else:
                entries.append(make_entry(result))
                _save(config, entries)
    elif action == "delete":
        entries = [entry for entry in entries if entry["id"] != request.form.get("id")]
        _save(config, entries)

    listing = "".join(entry_html(entry) for entry in reversed(entries)) or "<p>The notebook is empty.</p>"
    return html.page(request, "Notebook", FORM + message + listing)
