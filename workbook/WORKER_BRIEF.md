# Worker brief

This is the brief for each worker agent at level 6 and level 7. The example card is C06. Use the card number that you got in place of C06.

The person or the orchestrator makes your workspace before you start, with `git worktree add .worktrees/C06 -b C06`.

1. Do card C06 from `BACKLOG.md`.
2. Work only in `.worktrees/C06`. Change no file outside it. You start in the capstone folder, so each path that you use starts with `.worktrees/C06/`.
3. Run each command alone. Do not join commands with `&&`, `;` or `|`.
4. Edit files with your file tools, not with shell commands.
5. Run no git command.
6. Before you stop, run `cd .worktrees/C06` as its own command. Then run the tests: `python -m unittest` or `python3 -m unittest`, the same command that the person uses. If `python` is not a command, use `python3`.
7. Write `report-C06.md` in `.worktrees/C06`. Write what you did, the test result and each question.

For each question, choose a safe default, do the work, and record the choice in the report.
