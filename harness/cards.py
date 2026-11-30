"""Read the cards from BACKLOG.md. This part of the harness is complete."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

CARD_HEADING = re.compile(r"^## (C\d{2}) (\S+)\s*$")
CARD_FIELDS = re.compile(
    r"^Size: (?P<size>[SML]) \| Parallel safe: (?P<safe>yes|no) \| Level: (?P<level>.+?) \| Needs: (?P<needs>.+?)\s*$"
)
TEST_FILE = re.compile(r"(tests/test_\w+\.py)")
CONVENTIONS = "## Conventions for all cards"


@dataclass
class Card:
    id: str
    slug: str
    size: str
    parallel_safe: bool
    level: str
    needs: list[str] = field(default_factory=list)
    text: str = ""
    test_file: str | None = None


def read_cards(path: str | Path = "BACKLOG.md") -> list[Card]:
    """Return the cards in the backlog, in the order of the file."""
    cards: list[Card] = []
    lines: list[str] = []
    heading = None

    def finish():
        if heading is None:
            return
        text = "\n".join(lines).strip()
        fields = CARD_FIELDS.match(lines[1]) if len(lines) > 1 else None
        if not fields:
            raise ValueError(f"The card {heading.group(1)} has no Size line.")
        needs = [] if fields["needs"].strip() == "-" else [n.strip() for n in fields["needs"].split(",")]
        tests = TEST_FILE.search(text)
        cards.append(
            Card(
                id=heading.group(1),
                slug=heading.group(2),
                size=fields["size"],
                parallel_safe=fields["safe"] == "yes",
                level=fields["level"],
                needs=needs,
                text=text,
                test_file=tests.group(1) if tests else None,
            )
        )

    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            finish()
            heading = CARD_HEADING.match(line)
            lines = [line] if heading else []
        elif heading is not None:
            lines.append(line)
    finish()
    return cards


def read_conventions(path: str | Path = "BACKLOG.md") -> str:
    """Return the "Conventions for all cards" section of the backlog."""
    text = Path(path).read_text(encoding="utf-8")
    start = text.find(CONVENTIONS)
    if start < 0:
        return ""
    end = text.find("\n## ", start + len(CONVENTIONS))
    return text[start : end if end > 0 else None].strip()
