"""The level 8 harness: python -m harness --cards C09,C10 --parallel 3 --retry

Reference answer (checkpoint after-L8). See HARNESS_SPEC.md.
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

PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORK = ".harness"
FAKE_CODER = ["{python}", "-m", "harness.fake_coder"]
RETRY_MARK = "The tests failed"


@dataclass
class Result:
    card_id: str
    result: str = "FAIL"
    tries: int = 0
    seconds: float = 0.0
    reason: str = ""


def git(folder, *args) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=False)


def load_settings(root: Path) -> tuple[list[str], float]:
    path = root / "config.json"
    values = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    return list(values.get("harness_command", FAKE_CODER)), float(values.get("harness_timeout", 900))


def is_complete(root: Path, card: Card) -> bool:
    return bool(card.test_file) and (root / card.test_file).is_file()


def select(cards: list[Card], root: Path, ids: list[str], next_n: int) -> list[Card]:
    """The cards that the user names, or the next N parallel-safe cards that are not complete."""
    if ids:
        by_id = {card.id: card for card in cards}
        unknown = [card_id for card_id in ids if card_id not in by_id]
        if unknown:
            raise ValueError(f"Unknown cards: {', '.join(unknown)}")
        return [by_id[card_id] for card_id in ids]
    return [card for card in cards if card.parallel_safe and not is_complete(root, card)][:next_n]


def build_prompt(card: Card, conventions: str, failure: str | None = None) -> str:
    parts = [
        "Complete this backlog card in the current folder.",
        conventions,
        card.text,
        f"Write the test file {card.test_file}. Run python -m unittest and make all tests pass. "
        "Do not run git commands. Do not change files outside the current folder.",
    ]
    if failure:
        parts.append(f"{RETRY_MARK}. Change the code so that they pass. This is the test output:\n{failure[-4000:]}")
    return "\n\n".join(parts)


def run_agent(command: list[str], timeout: float, prompt: str, workspace: Path) -> tuple[bool, str]:
    """Run the coding agent in headless mode in the workspace."""
    words = [word.replace("{python}", sys.executable) for word in command]
    stdin = prompt
    if any("{prompt}" in word for word in words):
        words, stdin = [word.replace("{prompt}", prompt) for word in words], ""
    path = os.pathsep.join(filter(None, [str(PROJECT_ROOT), os.environ.get("PYTHONPATH")]))
    try:
        done = subprocess.run(
            words,
            input=stdin,
            cwd=workspace,
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ, "PYTHONPATH": path},
        )
    except FileNotFoundError:
        return False, f"agent command not found: {words[0]}"
    except subprocess.TimeoutExpired:
        return False, f"agent time limit ({timeout:g} s)"
    if done.returncode != 0:
        return False, f"agent exit code {done.returncode}"
    return True, done.stdout


def run_tests(folder: Path, test_file: str | None) -> tuple[bool, str]:
    if test_file and not (folder / test_file).is_file():
        return False, f"no test file {test_file}"
    done = subprocess.run(
        [sys.executable, "-m", "unittest", "-q"], cwd=folder, capture_output=True, text=True, timeout=600
    )
    return done.returncode == 0, done.stdout + done.stderr


def make_workspace(root: Path, card: Card) -> Path:
    remove_workspace(root, card)
    path = root / WORK / card.id
    added = git(root, "worktree", "add", "-q", "-b", f"harness/{card.id}", str(path), "HEAD")
    if added.returncode != 0:
        raise RuntimeError(added.stderr.strip())
    return path


def remove_workspace(root: Path, card: Card) -> None:
    git(root, "worktree", "remove", "--force", str(root / WORK / card.id))
    git(root, "worktree", "prune")
    git(root, "branch", "-D", f"harness/{card.id}")


def work_on(card: Card, workspace: Path, command, timeout, conventions, retry: bool) -> Result:
    """Agent, tests, retry and commit, in the workspace. This runs in a worker thread."""
    started = time.monotonic()
    result = Result(card.id)
    failure = None
    try:
        for attempt in range(1, 3 if retry else 2):
            result.tries = attempt
            ok, output = run_agent(command, timeout, build_prompt(card, conventions, failure), workspace)
            if not ok:
                result.reason = output
                break
            ok, output = run_tests(workspace, card.test_file)
            if ok:
                git(workspace, "add", "-A")
                committed = git(workspace, "commit", "-q", "-m", f"{card.id} {card.slug} (harness)")
                result.result, result.reason = ("PASS", "") if committed.returncode == 0 else ("FAIL", "commit failed")
                break
            result.reason = output if output.startswith("no test file") else "tests fail"
            failure = output
    except Exception as error:  # A card error must not stop the other cards.
        result.result, result.reason = "FAIL", str(error)
    result.seconds = time.monotonic() - started
    return result


def integrate(root: Path, card: Card) -> tuple[bool, str]:
    """Merge the card branch. Run the tests again. Cancel the merge if either fails."""
    if git(root, "merge", "--no-ff", "--no-commit", f"harness/{card.id}").returncode != 0:
        git(root, "merge", "--abort")
        return False, "merge conflict"
    ok, _ = run_tests(root, card.test_file)
    if not ok:
        git(root, "merge", "--abort")
        return False, "tests fail after merge"
    git(root, "commit", "-q", "--no-edit", "-m", f"Merge {card.id} {card.slug} (harness)")
    return True, ""


def report_text(results: list[Result]) -> str:
    lines = ["Card  Result   Tries  Seconds  Reason"]
    for r in results:
        lines.append(f"{r.card_id:<5} {r.result:<8} {r.tries:<6} {r.seconds:<8.0f} {r.reason}".rstrip())
    return "\n".join(lines)


def run(root: Path, selected, cards, conventions, parallel: int, retry: bool) -> list[Result]:
    command, timeout = load_settings(root)
    done = {card.id for card in cards if is_complete(root, card)}
    results: dict[str, Result] = {}
    pending, running = list(selected), {}
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        while pending or running:
            for card in list(pending):
                if len(running) >= parallel:
                    break
                if all(need in done for need in card.needs):
                    pending.remove(card)
                    try:
                        workspace = make_workspace(root, card)
                    except RuntimeError as error:
                        results[card.id] = Result(card.id, reason=str(error))
                        continue
                    running[pool.submit(work_on, card, workspace, command, timeout, conventions, retry)] = card
            if not running:
                for card in pending:
                    missing = ",".join(need for need in card.needs if need not in done)
                    results[card.id] = Result(card.id, "BLOCKED", reason=f"needs {missing}")
                break
            finished, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in finished:
                card = running.pop(future)
                result = future.result()
                if result.result == "PASS":
                    ok, reason = integrate(root, card)
                    if ok:
                        done.add(card.id)
                    else:
                        result.result, result.reason = "FAIL", reason
                remove_workspace(root, card)
                results[card.id] = result
                print(f"{card.id} {result.result} {result.reason}".rstrip(), flush=True)
    return [results[card.id] for card in selected if card.id in results]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m harness", description="Do backlog cards with headless agents.")
    parser.add_argument("--cards", default="", help="card ids, separated by commas")
    parser.add_argument("--next", type=int, default=5, help="with no --cards, the number of cards to select")
    parser.add_argument("--parallel", type=int, default=1, help="the maximum number of agents at the same time")
    parser.add_argument("--retry", action="store_true", help="retry a failed card one time with the test output")
    parser.add_argument("--backlog", default="BACKLOG.md", help="the backlog file")
    args = parser.parse_args(argv)

    top = git(Path.cwd(), "rev-parse", "--show-toplevel")
    if top.returncode != 0:
        print("Run the harness in a git repository.")
        return 2
    root = Path(top.stdout.strip())
    if git(root, "status", "--porcelain").stdout.strip():
        print("The working tree has changes that are not committed. Commit them, then run the harness again.")
        return 2

    cards = read_cards(root / args.backlog)
    ids = [part.strip() for part in args.cards.split(",") if part.strip()]
    try:
        selected = select(cards, root, ids, args.next)
    except ValueError as error:
        print(error)
        return 2
    if not selected:
        print("There are no cards to do.")
        return 0

    results = run(root, selected, cards, read_conventions(root / args.backlog), max(1, args.parallel), args.retry)
    table = report_text(results)
    (root / WORK).mkdir(exist_ok=True)
    (root / WORK / "report.md").write_text(f"# Harness report\n\n```text\n{table}\n```\n", encoding="utf-8")
    print(table)
    return 0 if all(result.result == "PASS" for result in results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
