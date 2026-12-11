"""Card C09 tags: the Tags page. See BACKLOG.md.

/tags                                    each tag with its document count, and each document with its tags
/tags?tag=<tag>                          the documents that have this tag
POST /tags action=add doc=<id> tag=<t>   adds a tag to a document
POST /tags action=remove doc=<id> tag=<t>  removes a tag from a document
"""

from __future__ import annotations

from urllib.parse import quote

from kit import html
from kit.core import tags

TITLE = "Tags"
ORDER = 40

NOT_FOUND = "Document not found"


def _tag_link(tag: str) -> str:
    return f'<a href="/tags?tag={html.escape(quote(tag))}">{html.escape(tag)}</a>'


def _doc_link(doc: dict) -> str:
    return f'<a href="/library?id={html.escape(quote(doc["id"]))}">{html.escape(doc["title"])}</a>'


def _remove_button(doc_id: str, tag: str) -> str:
    return (
        '<form method="post" action="/tags" style="display:inline">'
        '<input type="hidden" name="action" value="remove">'
        f'<input type="hidden" name="doc" value="{html.escape(doc_id)}">'
        f'<input type="hidden" name="tag" value="{html.escape(tag)}">'
        f'{_tag_link(tag)} <button type="submit" title="Remove this tag">x</button></form>'
    )


def _add_form(doc_id: str) -> str:
    return (
        '<form method="post" action="/tags" style="display:inline">'
        '<input type="hidden" name="action" value="add">'
        f'<input type="hidden" name="doc" value="{html.escape(doc_id)}">'
        '<input type="text" name="tag" placeholder="New tag"> <button type="submit">Add</button></form>'
    )


def list_page(request, notice: str = ""):
    data_dir = request.config.data_dir
    documents = tags.documents_and_tags(data_dir)
    if not documents:
        return html.page(request, TITLE, notice + "<p>The library is empty.</p>")
    tag_counts = tags.counts(data_dir)
    if tag_counts:
        items = "".join(f"<li>{_tag_link(tag)} ({count})</li>" for tag, count in tag_counts)
        tag_list = f"<ul>{items}</ul>"
    else:
        tag_list = "<p>No tags yet.</p>"
    rows = "".join(
        f"<tr><td>{_doc_link(doc)}</td>"
        f"<td>{' '.join(_remove_button(doc['id'], tag) for tag in doc_tags)}</td>"
        f"<td>{_add_form(doc['id'])}</td></tr>"
        for doc, doc_tags in documents
    )
    body = (
        f"{notice}<h2>Tags</h2>{tag_list}"
        "<h2>Documents</h2><table><tr><th>Title</th><th>Tags</th><th>Add a tag</th></tr>"
        f"{rows}</table>"
    )
    return html.page(request, TITLE, body)


def tag_page(request, tag: str):
    documents = tags.documents_with(request.config.data_dir, tag)
    back = '<p><a href="/tags">All tags</a></p>'
    if not documents:
        return html.page(request, f"Tag: {tag}", back + "<p>No documents have this tag.</p>")
    items = "".join(f"<li>{_doc_link(doc)}</li>" for doc in documents)
    return html.page(request, f"Tag: {tag}", f"{back}<p>{len(documents)} documents.</p><ul>{items}</ul>")


def _error(message: str) -> str:
    return f'<p class="error">{html.escape(message)}</p>'


def change(request):
    action = request.form.get("action", "")
    doc_id = request.form.get("doc", "")
    tag = request.form.get("tag", "")
    data_dir = request.config.data_dir
    try:
        if action == "add":
            added = tags.add(data_dir, doc_id, tag)
            return list_page(request, f'<div class="card"><p>Added {html.escape(added)}.</p></div>')
        if action == "remove":
            if not tags.remove(data_dir, doc_id, tag):
                return list_page(request, _error("The document does not have this tag."))
            return list_page(request, f'<div class="card"><p>Removed {html.escape(tags.normalise(tag))}.</p></div>')
    except ValueError as error:
        return list_page(request, _error(str(error)))
    except KeyError:
        return list_page(request, _error(f"{NOT_FOUND}."))
    return list_page(request, _error("Unknown action."))


def handle(request):
    if request.method == "POST":
        return change(request)
    if "tag" in request.query:
        return tag_page(request, request.query["tag"])
    return list_page(request)
