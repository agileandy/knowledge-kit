"""Card C03 search: rank the passages for a query with BM25. See BACKLOG.md."""

from __future__ import annotations

import math
from collections import Counter

from kit.core import library
from kit.core.text import keywords

K1 = 1.5
B = 0.75


def search(data_dir, query: str, limit: int = 10) -> list[dict]:
    """Return a maximum of `limit` passages for the query, highest score first.

    Each result is {"passage_id", "document_id", "title", "text", "section", "line", "score"}.
    """
    terms = set(keywords(query))
    if not terms:
        return []
    rows = []
    for document in library.list_all(data_dir):
        for passage in document["passages"]:
            rows.append((document, passage, Counter(keywords(passage["text"]))))
    if not rows:
        return []

    average_length = sum(sum(counts.values()) for _, _, counts in rows) / len(rows) or 1
    frequency = {term: sum(1 for _, _, counts in rows if term in counts) for term in terms}

    results = []
    for document, passage, counts in rows:
        length = sum(counts.values())
        score = 0.0
        for term in terms:
            found = counts.get(term, 0)
            if not found:
                continue
            idf = math.log(1 + (len(rows) - frequency[term] + 0.5) / (frequency[term] + 0.5))
            score += idf * found * (K1 + 1) / (found + K1 * (1 - B + B * length / average_length))
        if score > 0:
            results.append(
                {
                    "passage_id": passage["id"],
                    "document_id": document["id"],
                    "title": document["title"],
                    "text": passage["text"],
                    "section": passage.get("section", ""),
                    "line": passage.get("line", 1),
                    "score": score,
                }
            )
    results.sort(key=lambda result: result["score"], reverse=True)
    return results[:limit]
