"""Card C03 search: score each passage against a query with BM25. See BACKLOG.md."""

from __future__ import annotations

import math
import re
from collections import Counter

MAX_RESULTS = 10
K1 = 1.5
B = 0.75

WORD = re.compile(r"[a-z0-9]+")
STOP_WORDS = frozenset(
    """
    a about above after again against all am an and any are as at be because been before being
    below between both but by can could did do does doing down during each few for from further
    had has have having he her here hers herself him himself his how i if in into is it its itself
    just me more most my myself no nor not now of off on once only or other our ours ourselves out
    over own same she should so some such than that the their theirs them themselves then there
    these they this those through to too under until up very was we were what when where which
    while who whom why will with would you your yours yourself yourselves
    """.split()
)


def tokens(text: str) -> list[str]:
    """The words of a text, in lower case, without common words."""
    return [word for word in WORD.findall(text.lower()) if word not in STOP_WORDS]


def citation_text(result: dict) -> str:
    """Card C04: "Title > Section, line N". Leave out the parts that the result does not have."""
    text = result["title"]
    if result.get("section"):
        text += f' > {result["section"]}'
    if result.get("line") is not None:
        text += f', line {result["line"]}'
    return text


def search(documents: list[dict], query: str, limit: int = MAX_RESULTS) -> list[dict]:
    """Return the passages that match the query best, highest score first.

    Each result is {"doc_id", "title", "index", "passage", "score", "section", "line"}.
    "section" and "line" come from the C04 citations. Without citations, they are "" and None.
    A passage with a score of 0 is not in the results.
    """
    terms = set(tokens(query))
    if not terms:
        return []

    passages = [
        (document, index, passage, Counter(tokens(passage)))
        for document in documents
        for index, passage in enumerate(document.get("passages", []))
    ]
    if not passages:
        return []

    total = len(passages)
    average_length = sum(sum(counts.values()) for *_, counts in passages) / total or 1
    document_frequency = {term: sum(1 for *_, counts in passages if term in counts) for term in terms}
    idf = {
        term: math.log(1 + (total - frequency + 0.5) / (frequency + 0.5))
        for term, frequency in document_frequency.items()
    }

    results = []
    for document, index, passage, counts in passages:
        length = sum(counts.values())
        score = 0.0
        for term in terms:
            frequency = counts.get(term, 0)
            if frequency:
                norm = frequency + K1 * (1 - B + B * length / average_length)
                score += idf[term] * frequency * (K1 + 1) / norm
        if score > 0:
            citations = document.get("citations") or []
            citation = citations[index] if index < len(citations) else {}
            results.append({
                "doc_id": document["id"],
                "title": document["title"],
                "index": index,
                "passage": passage,
                "score": round(score, 4),
                "section": citation.get("section", ""),
                "line": citation.get("line"),
            })

    results.sort(key=lambda result: (-result["score"], result["title"].lower(), result["index"]))
    return results[:limit]
