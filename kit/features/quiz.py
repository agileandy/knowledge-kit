"""Card C24 quiz: the Quiz page. See BACKLOG.md.

/quiz                     the list of documents
/quiz?id=<id>             the quiz for one document. If there is no quiz, the agent makes one.
POST /quiz id=<id>        "New quiz": the agent makes new questions
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import library
from kit.core import quiz as core
from kit.core.agent import AgentError

TITLE = "Quiz"
ORDER = 40

NOT_FOUND = "Document not found"


def list_page(request):
    documents = sorted(library.list_all(request.config.data_dir), key=lambda doc: doc["title"].lower())
    if not documents:
        return html.page(request, TITLE, "<p>The library is empty.</p>")
    rows = "".join(
        f'<li><a href="/quiz?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a></li>'
        for doc in documents
    )
    return html.page(request, TITLE, f"<p>Select a document to test what you remember.</p><ul>{rows}</ul>")


def _new_quiz_form(doc: dict) -> str:
    return (
        '<form method="post" action="/quiz">'
        f'<input type="hidden" name="id" value="{html.escape(doc["id"])}">'
        '<button type="submit" name="action" value="refresh">New quiz</button></form>'
    )


def _questions_html(questions: list[dict]) -> str:
    items = "".join(
        f'<li class="card"><details><summary>{html.escape(item["question"])}</summary>'
        f'<p>{html.escape(item["answer"])}</p></details></li>'
        for item in questions
    )
    return f"<p>Open a question to see its answer.</p><ol>{items}</ol>"


def quiz_page(request, doc: dict, refresh: bool):
    questions = core.get(request.config.data_dir, doc["id"])
    error = ""
    if refresh or questions is None:
        try:
            questions = core.make_quiz(request.config, doc)
        except (AgentError, core.QuizError, OSError) as failure:
            error = f'<p class="error">Could not get a quiz: {html.escape(str(failure))}</p>'
    body = (
        f'<p class="cite">{html.escape(doc["path"])}</p>'
        '<p><a href="/quiz">Back to the quizzes</a></p>'
        f"{error}"
    )
    if questions is not None:
        body += _questions_html(questions)
    body += _new_quiz_form(doc)
    return html.page(request, f"Quiz: {doc['title']}", body)


def handle(request):
    refresh = request.method == "POST"
    doc_id = (request.form if refresh else request.query).get("id")
    if doc_id is None:
        return list_page(request)
    doc = library.get(request.config.data_dir, doc_id)
    if doc is None:
        body = f'<p class="error">{NOT_FOUND}.</p><p><a href="/quiz">Back to the quizzes</a></p>'
        return html.page(request, NOT_FOUND, body, status=404)
    return quiz_page(request, doc, refresh)
