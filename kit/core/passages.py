"""Card C01 passages: split a document into passages. See BACKLOG.md."""

SIZE = 80
OVERLAP = 20


def split_passages(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Split text into passages of a maximum of `size` words.

    Each passage after the first starts with the last `overlap` words of the passage before it.
    """
    if overlap >= size:
        raise ValueError("overlap must be less than size")
    words = text.split()
    passages = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        passages.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - overlap
    return passages
