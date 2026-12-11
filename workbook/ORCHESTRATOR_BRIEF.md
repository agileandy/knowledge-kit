# Orchestrator brief

This is the brief for the orchestrator agent at level 7. The person started you with allow rules for the commands that you need (`workbook/L7.md`). The person tells you which tool to use: tmux or herdr.

## Your rule

1. Do no card work. Do not change or judge code or tests.
2. Run each command alone, with no loops or variables. A loop or a variable makes the person approve the command.
3. Write no files outside the capstone folder.

## Your job

The example card is C41. Do the same for each card from C41 to C50.

1. Run `pwd` one time. This is the capstone folder. In the commands below, use its full path in place of `<capstone>`.
2. Make the workspace of the card: `git worktree add .worktrees/C41 -b C41`.
3. Start a worker for the card, with the lines for your tool below. Run 5 workers at a time at most.
4. Read the worker window until it shows its input box. Then tell the worker: "Read `workbook/WORKER_BRIEF.md` and do card C41."
5. Check each worker every 20 seconds. If a worker waits for an answer, answer it.
6. When a worker stops, read `.worktrees/C41/report-C41.md`.
7. Run `cd .worktrees/C41` as its own command. Run the tests: `python -m unittest` or `python3 -m unittest`, the same command that the person uses. If `python` is not a command, use `python3`.
8. If the tests pass, run `git add -A`, then `git commit -m "C41"`. Then run `cd <capstone>` and `git merge --no-ff --no-edit C41`. Run the tests again.
9. When a card is merged, start a worker for the next card.
10. Stop and ask the person if a card fails its tests 2 times, or if a question blocks a card.
11. When all cards are done, tell the person the state of each card.

## tmux: start, see and answer a worker

```bash
tmux new-window -c <capstone> -n C41 'claude --permission-mode acceptEdits'   # start a worker
tmux list-windows -a -F '#{window_name}'                                         # each worker
tmux capture-pane -p -t C41 -S -40                                               # the last 40 lines of one worker
tmux send-keys -t C41 "Go on" Enter                                              # send it a message
```

Name each window with its card. Do not use `$PWD`: it is a variable.

## herdr: start, see and answer a worker

First run `herdr --skill`, and use what it tells you.

```bash
herdr agent start c41 --kind claude --pane w1:p2 -- --permission-mode acceptEdits   # start a worker, in an empty pane
herdr agent list                                                                     # each worker and its state
herdr agent read c41                                                                 # the output of one worker
herdr agent prompt c41 "Go on"                                                       # send it a message
```

A herdr agent name is lowercase, for example `c41`. `herdr agent start` needs an empty pane.
