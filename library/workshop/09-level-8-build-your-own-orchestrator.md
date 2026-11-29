# Level 8: Build Your Own Orchestrator

## What it is
At level 8 the developer builds a custom orchestrator. An orchestrator is a program that starts agents and manages them. The developer automates the workflow that the developer did by hand at level 7.

## What the developer does
The developer writes the rules for the workflow. The orchestrator reads a list of tasks and starts agents. It runs tests and keeps the results that pass. The developer reads the report and fixes the tasks that fail.

## The limit
Level 8 is the highest level in the list. The limit is now the quality of the task list and the tests. A weak task or a weak test gives a bad result at high speed.

## Practical tip
Start with a small harness that runs one task. Add a test run. Add one retry. Then add the task dependencies and the parallel runs. Test the harness on a small project first.
