"""Card C05 ask: the Ask page."""

from kit import html
from kit.core import library
from kit.core.agent import AgentError
from kit.core.ask import ask

TITLE = "Ask"
ORDER = 30


def form(question: str) -> str:
    return (
        '<form method="post" action="/ask">'
        f'<input type="text" name="question" value="{html.escape(question)}" placeholder="Ask your library">'
        "<p><button>Ask</button></p></form>"
    )


def answer_html(result: dict) -> str:
    """The answer and the passages that it cites. Other cards can use this too."""
    answer = html.escape(result["answer"]).replace("\n", "<br>")
    cited = []
    for number in result["cited"]:
        passage = result["passages"][number - 1]
        cite = library.citation(passage["title"], passage["section"], passage["line"])
        cited.append(
            f'<div class="card"><span class="cite">[{number}] {html.escape(cite)}</span>'
            f"<p>{html.escape(passage['text'])}</p></div>"
        )
    return f'<div class="card"><p>{answer}</p></div>' + "".join(cited)


def handle(request):
    question = (request.form.get("question") or request.query.get("q") or "").strip()
    if not question:
        return html.page(request, "Ask", form(""))
    try:
        result = ask(request.config, question)
    except AgentError as error:
        return html.page(request, "Ask", form(question) + f'<p class="error">{html.escape(str(error))}</p>')
    if result["answer"] is None:
        return html.page(request, "Ask", form(question) + f"<p>{html.escape(result['message'])}</p>")
    return html.page(request, "Ask", form(question) + answer_html(result))
