"""A fake AI agent for tests. It behaves like a headless agent command.

Usage: python -m kit.testing.fake_agent [prompt ...]
If there are no arguments, it reads the prompt from standard input.

Environment variables:
  KIT_FAKE_REPLY       the reply to print (default: a fixed answer)
  KIT_FAKE_REPLY_FILE  a file that holds the reply
  KIT_FAKE_LOG         a file to write the prompt to, so a test can check it
  KIT_FAKE_EXIT        an exit code to fail with
  KIT_FAKE_SLEEP       seconds to wait before the reply (for time limit tests)
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

DEFAULT_REPLY = "This is a fake answer from the fake agent [1]."


def main(argv: list[str]) -> int:
    prompt = " ".join(argv) if argv else sys.stdin.read()

    log = os.environ.get("KIT_FAKE_LOG")
    if log:
        Path(log).write_text(prompt, encoding="utf-8")

    time.sleep(float(os.environ.get("KIT_FAKE_SLEEP", "0")))

    exit_code = int(os.environ.get("KIT_FAKE_EXIT", "0"))
    if exit_code:
        print("fake agent failed", file=sys.stderr)
        return exit_code

    reply_file = os.environ.get("KIT_FAKE_REPLY_FILE")
    if reply_file:
        reply = Path(reply_file).read_text(encoding="utf-8")
    else:
        reply = os.environ.get("KIT_FAKE_REPLY", DEFAULT_REPLY)
    print(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
