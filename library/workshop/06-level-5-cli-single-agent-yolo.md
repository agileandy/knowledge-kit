# Level 5: CLI, Single Agent, YOLO

## What it is
At level 5 the developer works in the CLI (command line interface) with one agent. Approvals are off. The IDE is no longer the main tool. Diffs scroll by in the terminal while the agent works.

## What the developer does
The developer gives the agent a task in plain text. The agent reads files, runs commands and edits code. The developer watches the diffs and reads the final summary. The developer runs the tests and reads the result.

## The limit
There is only one agent. While the agent works on a long task, the developer waits or does other work. The developer moves to level 6 when the waiting time is the biggest cost.

## Practical tip
Write a context file for the project before you start. Ask the agent for a plan first and then ask it to execute the plan. Use a test run to decide when the task is done. Save a Git version before each run.
