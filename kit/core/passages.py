"""Card C01 passages: split a document into passages. See BACKLOG.md."""

SIZE = 80
OVERLAP = 20


def split_passages(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Split text into passages of a maximum of `size` words.

    Each passage after the first starts with the last `overlap` words of the passage before it.
    """
    if overlap >= size:
        raise ValueError("overlap must be less than size")
    if size < 1 or overlap < 0:
        raise ValueError("size must be positive and overlap must not be negative")

    words = text.split()
    if not words:
        return []

    step = size - overlap
    passages = []
    start = 0
    while True:
        passages.append(" ".join(words[start:start + size]))
        if start + size >= len(words):
            break
        start += step
    return passages
