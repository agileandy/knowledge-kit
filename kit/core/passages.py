"""Card C01 passages: split a document into passages. See BACKLOG.md.

Card C04 citations adds split_with_citations: each passage keeps its start line and section.
"""

from __future__ import annotations

import re

HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
SIZE = 80
OVERLAP = 20


def _windows(count: int, size: int, overlap: int):
    """Yield (start, end) word positions for passages of `size` words with `overlap` words."""
    if overlap >= size:
        raise ValueError("overlap must be less than size")
    start = 0
    while start < count:
        end = min(start + size, count)
        yield start, end
        if end == count:
            break
        start = end - overlap


def split_passages(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Split text into passages of a maximum of `size` words.

    Each passage after the first starts with the last `overlap` words of the passage before it.
    """
    words = text.split()
    return [" ".join(words[start:end]) for start, end in _windows(len(words), size, overlap)]


def split_with_citations(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[dict]:
    """Split text like split_passages. Each passage is {"text", "line", "section"}.

    `line` is the line of the first word (the first line is 1).
    `section` is the nearest markdown heading at or above that line, or "".
    """
    words, lines, sections = [], [], []
    section = ""
    for number, line in enumerate(text.splitlines(), start=1):
        match = HEADING.match(line.strip())
        if match:
            section = match.group(1)
        for word in line.split():
            words.append(word)
            lines.append(number)
            sections.append(section)
    return [
        {"text": " ".join(words[start:end]), "line": lines[start], "section": sections[start]}
        for start, end in _windows(len(words), size, overlap)
    ]
