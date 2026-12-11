"""The level 8 harness: python -m harness --cards C09,C10 --parallel 3 --retry

SKELETON. Give workbook/HARNESS_SPEC.md and this file to your agent, and let it complete each TODO.
Check each tier: python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from harness.cards import Card, read_cards, read_conventions

PROJECT_ROOT = Path(__file__).resolve().parents[1]  # Put this on PYTHONPATH for the agent (the fake coder needs it).
WORK = ".harness"
FAKE_CODER = ["{python}", "-m", "harness.fake_coder"]
RETRY_MARK = "The tests failed"
FAKE_REFUSED = (
    "harness_command in config.json runs the fake coder. The fake coder writes only an empty test,\n"
    "so each card would PASS with no feature code. Put your agent command in harness_command\n"
    "(level 8, step 3), and commit it. The checks use --fake. Do not use it for real cards."
)


@dataclass
class Result:
    card_id: str
    result: str = "FAIL"  # PASS, FAIL or BLOCKED
    tries: int = 0
    seconds: float = 0.0
    reason: str = ""


def git(folder, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=False)


def load_settings(root: Path) -> tuple[list[str], float]:
    path = root / "config.json"
    values = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return list(values.get("harness_command", FAKE_CODER)), float(values.get("harness_timeout", 900))


def select(cards: list[Card], root: Path, ids: list[str], next_n: int) -> list[Card]:
    """TODO (Bronze): the cards that the user names. Raise ValueError for an unknown id.
    TODO (Silver): with no ids, the next N parallel-safe cards that are not complete."""
    raise NotImplementedError


def build_prompt(card: Card, conventions: str, failure: str | None = None) -> str:
    """TODO (Bronze): the prompt in workbook/HARNESS_SPEC.md. TODO (Gold): add RETRY_MARK and the failure output."""
    raise NotImplementedError


def run_agent(command: list[str], timeout: float, prompt: str, workspace: Path) -> tuple[bool, str]:
    """TODO (Bronze): run the agent command in the workspace, with the time limit. Return (ok, output)."""
    raise NotImplementedError


def run_tests(folder: Path, test_file: str | None) -> tuple[bool, str]:
    """TODO (Bronze): fail if the test file is missing. Else run python -m unittest in the folder."""
    raise NotImplementedError


def make_workspace(root: Path, card: Card) -> Path:
    """TODO (Bronze): a git worktree in .harness/<card id> on a new branch harness/<card id>."""
    raise NotImplementedError


def remove_workspace(root: Path, card: Card) -> None:
    """TODO (Bronze): remove the worktree and the card branch."""
    raise NotImplementedError


def integrate(root: Path, card: Card) -> tuple[bool, str]:
    """TODO (Bronze): merge the card branch and run the tests again. Cancel the merge if either fails."""
    raise NotImplementedError


def run(root: Path, selected, cards, conventions, parallel: int, retry: bool) -> list[Result]:
    """TODO (Bronze): for each card: workspace, agent, tests, commit, integrate, clean. One Result for each card.
    TODO (Silver): up to `parallel` agents at the same time. Start a card only when its needs are complete.
    Integrate in this thread, one card at a time. A card whose needs cannot complete is BLOCKED.
    TODO (Gold): if `retry`, run the agent one more time with the test output."""
    raise NotImplementedError


def report_text(results: list[Result]) -> str:
    lines = ["Card  Result   Tries  Seconds  Reason"]
    for r in results:
        lines.append(f"{r.card_id:<5} {r.result:<8} {r.tries:<6} {r.seconds:<8.0f} {r.reason}".rstrip())
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m harness", description="Do backlog cards with headless agents.")
    parser.add_argument("--cards", default="", help="card ids, separated by commas")
    parser.add_argument("--next", type=int, default=5, help="with no --cards, the number of cards to select")
    parser.add_argument("--parallel", type=int, default=1, help="the maximum number of agents at the same time")
    parser.add_argument("--retry", action="store_true", help="retry a failed card one time with the test output")
    parser.add_argument("--backlog", default="BACKLOG.md", help="the backlog file")
    parser.add_argument("--fake", action="store_true", help="use the fake coder. Only for the checks.")
    args = parser.parse_args(argv)

    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip() or ".")
    command, _ = load_settings(root)
    if not args.fake and any("harness.fake_coder" in word for word in command):
        print(FAKE_REFUSED)
        return 2
    # TODO (Silver): stop with exit code 2 if the working tree has changes that are not committed.

    cards = read_cards(root / args.backlog)
    ids = [part.strip() for part in args.cards.split(",") if part.strip()]
    try:
        selected = select(cards, root, ids, args.next)
    except ValueError as error:
        print(error)
        return 2

    results = run(root, selected, cards, read_conventions(root / args.backlog), max(1, args.parallel), args.retry)
    table = report_text(results)
    (root / WORK).mkdir(exist_ok=True)
    (root / WORK / "report.md").write_text(f"# Harness report\n\n```text\n{table}\n```\n", encoding="utf-8")
    print(table)
    return 0 if all(result.result == "PASS" for result in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
