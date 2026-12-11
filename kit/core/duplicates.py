"""Card C21 duplicates: pairs of passages from different documents that are almost the same. See BACKLOG.md.

Two passages are almost the same if the Jaccard similarity of their 5-word sequences (shingles) is
THRESHOLD or more. Words are in lower case without punctuation. Common words are kept, because they
are part of the sequence. A passage with less than 5 words has no shingles, so it is never a pair.
"""

from __future__ import annotations

from collections import defaultdict
from itertools import combinations

from kit.core.search import WORD

SHINGLE_SIZE = 5
THRESHOLD = 0.6


def shingles(text: str, size: int = SHINGLE_SIZE) -> set[tuple[str, ...]]:
    """The set of all sequences of `size` words in a text."""
    words = WORD.findall(text.lower())
    return {tuple(words[start:start + size]) for start in range(len(words) - size + 1)}


def jaccard(first: set, second: set) -> float:
    """The number of shared items divided by the number of all items, from 0 to 1. Empty sets give 0."""
    union = len(first | second)
    return len(first & second) / union if union else 0.0


def _citation(document: dict, index: int) -> dict:
    citations = document.get("citations") or []
    citation = citations[index] if index < len(citations) else {}
    return {
        "doc_id": document["id"],
        "title": document["title"],
        "index": index,
        "passage": document["passages"][index],
        "section": citation.get("section", ""),
        "line": citation.get("line"),
    }


def duplicates(documents: list[dict], threshold: float = THRESHOLD) -> list[dict]:
    """All pairs of passages from different documents with a similarity of `threshold` or more.

    Each pair is {"score", "first", "second"}. "first" and "second" are
    {"doc_id", "title", "index", "passage", "section", "line"}. "first" is from the document that is
    earlier in `documents`. The pairs are sorted by score, highest first.
    """
    passages = []  # (document position, document, passage index, shingles)
    for position, document in enumerate(documents):
        for index, passage in enumerate(document.get("passages") or []):
            passage_shingles = shingles(passage)
            if passage_shingles:
                passages.append((position, document, index, passage_shingles))

    # Compare only the passages that share one or more shingles.
    index_of_shingle = defaultdict(set)
    for number, (*_, passage_shingles) in enumerate(passages):
        for shingle in passage_shingles:
            index_of_shingle[shingle].add(number)
    candidates = set()
    for numbers in index_of_shingle.values():
        candidates.update(combinations(sorted(numbers), 2))

    pairs = []
    for one, two in candidates:
        position_one, doc_one, index_one, shingles_one = passages[one]
        position_two, doc_two, index_two, shingles_two = passages[two]
        if position_one == position_two:
            continue
        score = jaccard(shingles_one, shingles_two)
        if score >= threshold:
            pairs.append({
                "score": round(score, 4),
                "first": _citation(doc_one, index_one),
                "second": _citation(doc_two, index_two),
                "_order": (position_one, index_one, position_two, index_two),
            })
    pairs.sort(key=lambda pair: (-pair["score"], pair["_order"]))
    for pair in pairs:
        del pair["_order"]
    return pairs
