# Harness specification (level 8)

At level 8, you build a harness. The harness does backlog cards with no hand management. You do not write the harness by hand. You give this specification and the skeleton to your agent, and the agent builds it.

## Outcome

You run one command. The harness does a set of cards from `BACKLOG.md`. It keeps only the results that pass the tests. Then it reports each result. You do no manual actions while it runs.

## What you get

| File | Contents | Status |
|---|---|---|
| `harness/cards.py` | Reads the cards from `BACKLOG.md`. | Complete. Do not change it. |
| `harness/fake_coder.py` | A fake coding agent for the checks. | Complete. Do not change it. |
| `harness/checks/check_harness.py` | The checks for each tier. | Complete. Do not change it. |
| `harness/__main__.py` | The skeleton of the harness. | You complete it. |

## The loop

For each card, the harness does these steps:

1. **Select.** Use the cards that the user names. If the user names no cards, use the first N parallel-safe cards that are not complete.
2. **Wait for needs.** Start a card only when each card in its "Needs" field is complete.
3. **Make a workspace.** Make a git worktree for the card in `.harness/<card id>`, on a new branch `harness/<card id>`.
4. **Give the card to the agent.** Run the harness agent command in headless mode in the workspace, with the card prompt.
5. **Run the tests.** Run `python -m unittest` in the workspace. The card's test file must exist, and all tests must pass.
6. **Retry (gold).** If the tests fail, give the agent the test output and run it one more time.
7. **Commit.** Commit the workspace changes on the card branch.
8. **Integrate.** Merge the card branch into your current branch. Run the tests again after the merge. If the merge fails or the tests fail, cancel the merge.
9. **Clean.** Remove the workspace and the card branch.
10. **Report.** Show the result of each card and write it to `.harness/report.md`.

## Rules

1. The harness must not start if the working tree has changes that are not committed.
2. The harness must not integrate a card that fails its tests.
3. A failed card must not change your branch.
4. A card is complete if its test file exists on your branch. The test file is the file in the "Tests" line of the card. `harness/cards.py` reads it for you.
5. The agent works only in the workspace for its card. The prompt tells the agent not to run git commands. The harness does all the git work.
6. Each agent run has a time limit. A run that does not finish in the time limit fails.
7. Only the harness integrates. Integration happens one card at a time, also when the agents work in parallel.

## Configuration

Add these keys to `config.json`:

| Key | Meaning | Default |
|---|---|---|
| `harness_command` | The command that runs your coding agent in headless mode, as a list of words. `{prompt}` is the prompt. With no `{prompt}`, the prompt goes to standard input. `{python}` is the Python that runs the harness. | The fake coder |
| `harness_timeout` | Seconds for each agent run. | 900 |

Caution: The harness agent must edit files with no approvals. Use the auto-approve setting of your agent only for the workspace folder.

## The prompt

The prompt has these parts:

1. One sentence that tells the agent to complete the card in the current folder.
2. The conventions from the top of `BACKLOG.md`.
3. The full text of the card.
4. These instructions: write the test file that the card names, run `python -m unittest`, do not run git commands, and do not change files outside the current folder.
5. For a retry: the words "The tests failed", then the output of the failed tests. The fake coder uses these words to find a retry.

## The command

```bash
python -m harness --cards C09,C10,C12 --parallel 3 --retry
```

| Option | Meaning | Default |
|---|---|---|
| `--cards` | The card ids to do, separated by commas. | The first N parallel-safe cards that are not complete. N comes from `--next`. |
| `--next N` | If there is no `--cards`, the number of cards to select. | 5 |
| `--parallel N` | The maximum number of agents at the same time. | 1 |
| `--retry` | Retry a failed card one time, with the test output. | Off |
| `--backlog` | The backlog file. | `BACKLOG.md` |
| `--fake` | Use the fake coder. Only for the checks. Without it, the harness refuses the fake coder (exit code 2). | Off |

The exit code is 0 if all cards pass. It is 1 if a card fails. It is 2 if the harness cannot start.

## The report

The report has one row for each card:

```text
Card  Result   Tries  Seconds  Reason
C09   PASS     1      84
C10   FAIL     2      301      tests fail
C12   BLOCKED  0      0        needs C11
```

The results are PASS, FAIL and BLOCKED. Each FAIL and BLOCKED row has a reason.

## Tiers

Complete one tier, then go to the next tier.

| Tier | The harness can | Check |
|---|---|---|
| Bronze | Do the selected cards in sequence, integrate the cards that pass, and report pass or fail. | `-k Bronze` |
| Silver | Do cards in parallel, wait for needs, refuse a dirty working tree, and cancel a merge that conflicts. | `-k Silver` |
| Gold | Retry a failed card one time with the test output. Then run the harness on card C26 (concepts, size L). | `-k Gold` |

Run the checks for a tier:

```bash
python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze
```

The checks use the fake coder in a temporary git repository. They do not call a real agent.

## Not in scope

- A user interface. The harness is a command.
- A queue that runs all the time. The harness stops when its cards are done.
- Cards that are not parallel safe, unless you name them with `--cards`.
