"""Card C07 notebook: the Notebook page. See BACKLOG.md."""

from kit import html
from kit.app import Response
from kit.core import notebook
from kit.core.agent import AgentError

TITLE = "Notebook"
ORDER = 35

NO_MATCH = "Nothing in your library matches this question"

FORM = (
    '<form method="post" action="/notebook"><input type="hidden" name="action" value="ask">'
    '<input type="text" name="q" placeholder="Ask a question and save the answer" autofocus> '
    '<button type="submit">Ask and save</button></form>'
    '<p><a href="/notebook?export=1">Export</a> the notebook as markdown.</p>'
)


def entry_html(entry: dict) -> str:
    citations = "".join(
        f'<li class="cite">[{c["number"]}] {html.escape(c["citation"])}</li>' for c in entry["citations"]
    )
    return (
        '<div class="card">'
        f'<strong>{html.escape(entry["question"])}</strong> <span class="cite">{html.escape(entry["date"])}</span>'
        f'<p>{html.escape(entry["answer"])}</p>'
        f"<ul>{citations}</ul>"
        '<form method="post" action="/notebook"><input type="hidden" name="action" value="delete">'
        f'<input type="hidden" name="id" value="{entry["id"]}"><button type="submit">Delete</button></form>'
        "</div>"
    )


def show(request, message: str = "") -> Response:
    items = "".join(entry_html(entry) for entry in notebook.entries(request.config.data_dir))
    if not items:
        items = "<p>The notebook is empty.</p>"
    return html.page(request, TITLE, FORM + message + items)


def export(request) -> Response:
    return Response(
        body=notebook.to_markdown(request.config.data_dir),
        content_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="notebook.md"'},
    )


def handle(request):
    if request.method != "POST":
        if request.query.get("export"):
            return export(request)
        return show(request)

    action = request.form.get("action", "")
    if action == "delete":
        try:
            entry_id = int(request.form.get("id", ""))
        except ValueError:
            return show(request, '<p class="error">This entry does not exist.</p>')
        if not notebook.delete(request.config.data_dir, entry_id):
            return show(request, '<p class="error">This entry does not exist.</p>')
        return show(request)

    question = request.form.get("q", "").strip()
    if not question:
        return show(request)
    try:
        entry = notebook.ask_and_save(request.config, question)
    except AgentError as error:
        return show(request, f'<p class="error">{html.escape(str(error))}</p>')
    if entry is None:
        return show(request, f"<p>{NO_MATCH}</p>")
    return show(request)
