"""Card C05 ask: the Ask page. See BACKLOG.md."""

from kit import html
from kit.core.agent import AgentError
from kit.core.ask import ask
from kit.core.search import citation_text

TITLE = "Ask"
ORDER = 30

NO_MATCH = "Nothing in your library matches this question"


def form(question: str) -> str:
    return (
        '<form method="get" action="/ask">'
        f'<input type="text" name="q" value="{html.escape(question)}" placeholder="Ask a question" autofocus> '
        '<button type="submit">Ask</button></form>'
    )


def cited_html(number: int, passage: dict) -> str:
    return (
        '<div class="card">'
        f'<strong>[{number}] {html.escape(citation_text(passage))}</strong>'
        f'<p>{html.escape(passage["passage"])}</p></div>'
    )


def handle(request):
    question = request.query.get("q", "").strip()
    if not question:
        return html.page(request, TITLE, form(""))

    try:
        result = ask(request.config, question)
    except AgentError as error:
        return html.page(request, TITLE, form(question) + f'<p class="error">{html.escape(str(error))}</p>')

    if result["answer"] is None:
        return html.page(request, TITLE, form(question) + f"<p>{NO_MATCH}</p>")

    body = form(question) + f'<div class="card"><p>{html.escape(result["answer"])}</p></div>'
    body += "".join(cited_html(number, result["passages"][number - 1]) for number in result["cited"])
    return html.page(request, TITLE, body)
