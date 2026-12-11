"""Card C01 passages: split a document into passages. See BACKLOG.md.

Card C04 citations: passage_citations gives the section heading and start line of each passage.
"""

import re

SIZE = 80
OVERLAP = 20
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")


def _starts(word_count: int, size: int, overlap: int) -> list[int]:
    """The index of the first word of each passage."""
    if overlap >= size:
        raise ValueError("overlap must be less than size")
    if size < 1 or overlap < 0:
        raise ValueError("size must be positive and overlap must not be negative")
    if word_count == 0:
        return []
    step = size - overlap
    starts = [0]
    while starts[-1] + size < word_count:
        starts.append(starts[-1] + step)
    return starts


def split_passages(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Split text into passages of a maximum of `size` words.

    Each passage after the first starts with the last `overlap` words of the passage before it.
    """
    words = text.split()
    return [" ".join(words[start:start + size]) for start in _starts(len(words), size, overlap)]


def passage_citations(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[dict]:
    """One {"section", "line"} for each passage of split_passages, in the same order.

    "line" is the line number (from 1) of the first word of the passage.
    "section" is the nearest markdown heading at or above that line, or "" if there is none.
    """
    word_lines = []  # the line number of each word
    word_sections = []  # the section of each word
    section = ""
    for number, line in enumerate(text.splitlines(), start=1):
        match = HEADING.match(line.strip())
        if match:
            section = match.group(1)
        for _ in line.split():
            word_lines.append(number)
            word_sections.append(section)
    return [
        {"section": word_sections[start], "line": word_lines[start]}
        for start in _starts(len(word_lines), size, overlap)
    ]
