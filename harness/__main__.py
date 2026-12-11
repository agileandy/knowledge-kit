"""The level 8 harness: python -m harness --cards C09,C10 --parallel 3 --retry

SKELETON. Give workbook/HARNESS_SPEC.md and this file to your agent, and let it complete each TODO.
Check each tier: python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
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


TEST_TIMEOUT = 600  # Seconds for one test run. A test run that hangs must not stop the harness.
FAILURE_LIMIT = 12000  # Characters of test output in a retry prompt. The end of the output has the summary.


def branch_name(card: Card) -> str:
    return f"harness/{card.id}"


def workspace_path(root: Path, card: Card) -> Path:
    return root / WORK / card.id


def is_complete(root: Path, card: Card | None) -> bool:
    """A card is complete if its test file exists on the current branch (spec rule 4)."""
    return bool(card and card.test_file) and (root / card.test_file).is_file()


def select(cards: list[Card], root: Path, ids: list[str], next_n: int) -> list[Card]:
    """The cards that the user names, in the order the user names them. Raise ValueError for an unknown id.
    With no ids, the next N parallel-safe cards that are not complete, in backlog order."""
    by_id = {card.id: card for card in cards}
    if not ids:
        return [card for card in cards if card.parallel_safe and not is_complete(root, card)][:next_n]
    unknown = [card_id for card_id in ids if card_id not in by_id]
    if unknown:
        raise ValueError(f"These cards are not in the backlog: {', '.join(unknown)}")
    return [by_id[card_id] for card_id in dict.fromkeys(ids)]


def build_prompt(card: Card, conventions: str, failure: str | None = None) -> str:
    """The prompt in workbook/HARNESS_SPEC.md. For a retry, RETRY_MARK and the end of the failure output."""
    retry_part = ""
    if failure is not None:
        tail = failure[-FAILURE_LIMIT:]
        cut = "(The start of the output is not shown.)\n" if len(failure) > FAILURE_LIMIT else ""
        retry_part = f"{RETRY_MARK} after your last run. Fix the code so that all tests pass.\n{cut}{tail}"
    parts = [
        f"Complete the backlog card {card.id} ({card.slug}) in the current folder.",
        conventions,
        card.text,
        "Instructions:\n"
        f"- Write the test file that the card names: {card.test_file}.\n"
        "- Run `python -m unittest`. All tests must pass, not only the new ones.\n"
        "- Do not run git commands. The harness does all the git work.\n"
        "- Do not change files outside the current folder.",
        retry_part,
    ]
    return "\n\n".join(part for part in parts if part)


def run_agent(command: list[str], timeout: float, prompt: str, workspace: Path) -> tuple[bool, str]:
    """Run the agent command in the workspace, with the time limit. Return (ok, output)."""
    uses_argument = any("{prompt}" in word for word in command)
    words = [word.replace("{python}", sys.executable).replace("{prompt}", prompt) for word in command]
    path = os.pathsep.join(filter(None, [str(PROJECT_ROOT), os.environ.get("PYTHONPATH")]))
    try:
        done = subprocess.run(
            words,
            cwd=workspace,
            input=None if uses_argument else prompt,
            stdin=subprocess.DEVNULL if uses_argument else None,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "PYTHONPATH": path},
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"timeout after {timeout:.0f} seconds"
    except OSError as error:
        return False, f"agent did not start: {error}"
    output = done.stdout + done.stderr
    if done.returncode != 0:
        return False, f"agent exit code {done.returncode}\n{output}"
    return True, output


def run_tests(folder: Path, test_file: str | None) -> tuple[bool, str]:
    """Fail if the test file is missing. Else run python -m unittest in the folder."""
    if not test_file or not (folder / test_file).is_file():
        return False, f"no test file {test_file}"
    try:
        done = subprocess.run(
            [sys.executable, "-m", "unittest"],
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=TEST_TIMEOUT,
            env={**os.environ, "PYTHONPATH": str(folder)},
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"tests timeout after {TEST_TIMEOUT} seconds"
    return done.returncode == 0, done.stdout + done.stderr


def make_workspace(root: Path, card: Card) -> Path:
    """A git worktree in .harness/<card id> on a new branch harness/<card id>."""
    remove_workspace(root, card)  # A crashed earlier run can leave a worktree or a branch.
    path = workspace_path(root, card)
    path.parent.mkdir(exist_ok=True)
    done = git(root, "worktree", "add", "-b", branch_name(card), str(path), "HEAD")
    if done.returncode != 0:
        raise RuntimeError(f"cannot make the workspace: {done.stderr.strip()}")
    return path


def remove_workspace(root: Path, card: Card) -> None:
    """Remove the worktree and the card branch."""
    path = workspace_path(root, card)
    if path.exists():
        git(root, "worktree", "remove", "--force", str(path))
    git(root, "worktree", "prune")
    git(root, "branch", "-D", branch_name(card))


def commit_workspace(workspace: Path, card: Card) -> tuple[bool, str]:
    git(workspace, "add", "-A")
    done = git(workspace, "commit", "-q", "-m", f"{card.id} {card.slug}")
    return done.returncode == 0, done.stdout + done.stderr


def integrate(root: Path, card: Card) -> tuple[bool, str]:
    """Merge the card branch and run the tests again. Cancel the merge if either fails.

    The merge stops before its commit (--no-commit), so a cancel is only `git merge --abort`.
    """
    message = f"Merge {branch_name(card)}: {card.id} {card.slug}"
    done = git(root, "merge", "--no-ff", "--no-commit", branch_name(card))
    if done.returncode != 0:
        git(root, "merge", "--abort")
        return False, "merge fails"
    ok, output = run_tests(root, card.test_file)
    if not ok:
        git(root, "merge", "--abort")
        return False, "tests fail after merge"
    done = git(root, "commit", "-q", "-m", message)
    if done.returncode != 0:
        git(root, "merge", "--abort")
        return False, "merge commit fails"
    return True, output


def agent_and_tests(card: Card, workspace: Path, conventions: str, command: list[str], timeout: float, retry: bool):
    """The work of one card in a worker thread. No git here: the main thread does all the git work.
    If `retry` and the tests fail, run the agent one more time with the test output. An agent that fails
    or times out gets no retry: the spec retries only failed tests.
    Return (tries, reason). An empty reason means the tests pass."""
    failure = None
    tries = 0
    for _ in range(2 if retry else 1):
        tries += 1
        ok, output = run_agent(command, timeout, build_prompt(card, conventions, failure), workspace)
        if not ok:
            return tries, "timeout" if output.startswith("timeout") else "agent fails"
        ok, output = run_tests(workspace, card.test_file)
        if ok:
            return tries, ""
        failure = output
    return tries, "no test file" if failure.startswith("no test file") else "tests fail"


def finish_card(root: Path, card: Card, workspace: Path, reason: str) -> str:
    """In the main thread: commit and integrate a card whose tests pass. Return the reason it fails, or ""."""
    if reason:
        return reason
    ok, _ = commit_workspace(workspace, card)
    if not ok:
        return "commit fails"
    ok, reason = integrate(root, card)
    return "" if ok else reason


def run(root: Path, selected, cards, conventions, parallel: int, retry: bool) -> list[Result]:
    """Up to `parallel` agents at the same time. A card starts only when its needs are complete.
    This thread does all the git work, so integration happens one card at a time.
    A card whose needs cannot complete is BLOCKED. One Result for each card, in the selected order."""
    command, timeout = load_settings(root)
    by_id = {card.id: card for card in cards}
    results = {card.id: Result(card.id) for card in selected}
    pending = list(selected)
    running = {}  # future -> (card, workspace, start time)

    def missing_needs(card: Card) -> list[str]:
        return [need for need in card.needs if not is_complete(root, by_id.get(need))]

    def close(card: Card, result: str, reason: str, started: float | None = None) -> None:
        results[card.id].result, results[card.id].reason = result, reason
        if started is not None:
            results[card.id].seconds = time.monotonic() - started
        print(f"{card.id}: {result} {reason}".rstrip(), flush=True)

    def block_dead_cards() -> None:
        """BLOCKED: a need that is not complete and that no pending or running card can complete."""
        changed = True
        while changed:
            changed = False
            alive = {card.id for card in pending} | {card.id for card, _, _ in running.values()}
            for card in list(pending):
                dead = [need for need in missing_needs(card) if need not in alive]
                if dead:
                    pending.remove(card)
                    close(card, "BLOCKED", "needs " + ",".join(dead))
                    changed = True

    with ThreadPoolExecutor(max_workers=parallel) as pool:
        while pending or running:
            block_dead_cards()
            for card in [card for card in pending if not missing_needs(card)]:
                if len(running) >= parallel:
                    break
                pending.remove(card)
                started = time.monotonic()
                try:
                    workspace = make_workspace(root, card)
                except RuntimeError as error:
                    remove_workspace(root, card)
                    close(card, "FAIL", str(error), started)
                    continue
                results[card.id].tries = 1
                future = pool.submit(agent_and_tests, card, workspace, conventions, command, timeout, retry)
                running[future] = (card, workspace, started)
            if not running:
                for card in list(pending):  # The needs wait on each other in a cycle.
                    pending.remove(card)
                    close(card, "BLOCKED", "needs " + ",".join(missing_needs(card)))
                break
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                card, workspace, started = running.pop(future)
                try:
                    tries, reason = future.result()
                    results[card.id].tries = tries
                    reason = finish_card(root, card, workspace, reason)
                except Exception as error:  # noqa: BLE001 - one broken card must not stop the other cards.
                    reason = f"harness error: {error}"
                finally:
                    remove_workspace(root, card)
                close(card, "FAIL" if reason else "PASS", reason, started)
    return [results[card.id] for card in selected]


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
    changes = git(root, "status", "--porcelain")
    if changes.returncode != 0 or changes.stdout.strip():
        print("The working tree has changes that are not committed. Commit or remove them, then start again.")
        print(changes.stdout.rstrip() or changes.stderr.rstrip())
        return 2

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
