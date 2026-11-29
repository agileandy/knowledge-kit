"""Card C01 passages: split a document into passages. See BACKLOG.md."""

SIZE = 80
OVERLAP = 20


def split_passages(text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[str]:
    """Split text into passages of a maximum of `size` words.

    Each passage after the first starts with the last `overlap` words of the passage before it.
    """
    raise NotImplementedError("Card C01: write this function at level 1.")
