"""Card C20 related: the documents that are most similar to one document. See BACKLOG.md.

The score is the cosine similarity of the word counts of two documents. Common words are not counted.
The words come from the passages. Each passage after the first starts with the last OVERLAP words of
the passage before it, so these words are not counted again.
"""

from __future__ import annotations

import math
from collections import Counter

from kit.core.passages import OVERLAP
from kit.core.search import tokens

MAX_RELATED = 5


def word_counts(document: dict) -> Counter:
    """The count of each word in a document, without common words."""
    passages = document.get("passages") or []
    words = []
    for index, passage in enumerate(passages):
        passage_words = passage.split()
        words.extend(passage_words if index == 0 else passage_words[OVERLAP:])
    return Counter(tokens(" ".join(words)))


def cosine(first: dict, second: dict) -> float:
    """The cosine similarity of two word counts, from 0 to 1. Empty counts give 0."""
    if len(first) > len(second):
        first, second = second, first
    dot = sum(count * second.get(word, 0) for word, count in first.items())
    if not dot:
        return 0.0
    norm = math.sqrt(sum(c * c for c in first.values())) * math.sqrt(sum(c * c for c in second.values()))
    return dot / norm


def related(documents: list[dict], doc_id: str, limit: int = MAX_RELATED) -> list[dict]:
    """The documents most similar to the document with this id, highest score first.

    Each result is {"doc_id", "title", "score"}. The document itself is not in the results.
    A document with a score of 0 is not in the results. An unknown id gives an empty list.
    """
    target = next((document for document in documents if document["id"] == doc_id), None)
    if target is None:
        return []
    target_counts = word_counts(target)
    results = []
    for document in documents:
        if document["id"] == doc_id:
            continue
        score = cosine(target_counts, word_counts(document))
        if score > 0:
            results.append({"doc_id": document["id"], "title": document["title"], "score": round(score, 4)})
    results.sort(key=lambda result: (-result["score"], result["title"].lower(), result["doc_id"]))
    return results[:limit]
