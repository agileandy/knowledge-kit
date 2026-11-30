"""A fake coding agent for the harness checks. It behaves like a headless coding agent.

Usage: python -m harness.fake_coder [prompt ...]
If there are no arguments, it reads the prompt from standard input.

It finds the card id ("## C10 ...") and the test file ("Tests: tests/test_x.py") in the prompt.
Then it writes that test file in the current folder.

Environment variables (each holds card ids, separated by commas):
  KIT_FAKE_CODER_FAIL        write a test that fails
  KIT_FAKE_CODER_FAIL_FIRST  write a test that fails, unless the prompt is a retry
  KIT_FAKE_CODER_SHARED      also write shared.txt, so that parallel cards conflict
  KIT_FAKE_CODER_NOTHING     write nothing
And:
  KIT_FAKE_CODER_SLEEP       seconds to wait before the work
"""

from __future__ import annotations

import os
import re
import sys
import time
from pathlib import Path

RETRY_MARK = "The tests failed"


def _ids(name: str) -> set[str]:
    return {part.strip() for part in os.environ.get(name, "").split(",") if part.strip()}


def main(argv: list[str]) -> int:
    prompt = " ".join(argv) if argv else sys.stdin.read()
    card = re.search(r"^## (C\d{2}) ", prompt, re.MULTILINE)
    test_file = re.search(r"(tests/test_\w+\.py)", prompt)
    if not card or not test_file:
        print("fake coder: no card in the prompt", file=sys.stderr)
        return 1
    card_id = card.group(1)
    time.sleep(float(os.environ.get("KIT_FAKE_CODER_SLEEP", "0")))

    if card_id in _ids("KIT_FAKE_CODER_NOTHING"):
        print(f"fake coder: did nothing for {card_id}")
        return 0
    passes = card_id not in _ids("KIT_FAKE_CODER_FAIL")
    if card_id in _ids("KIT_FAKE_CODER_FAIL_FIRST") and RETRY_MARK not in prompt:
        passes = False

    path = Path(test_file.group(1))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "import unittest\n\n\n"
        f"class Card{card_id}Test(unittest.TestCase):\n"
        "    def test_card(self):\n"
        f"        self.assertTrue({passes})\n",
        encoding="utf-8",
    )
    if card_id in _ids("KIT_FAKE_CODER_SHARED"):
        Path("shared.txt").write_text(f"written by {card_id}\n", encoding="utf-8")
    print(f"fake coder: wrote {path} for {card_id}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
