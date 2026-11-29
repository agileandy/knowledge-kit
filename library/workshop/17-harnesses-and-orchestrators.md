# Harnesses and Orchestrators

## What a harness is
A harness is a program that runs agents on a list of tasks. An orchestrator is a harness that also manages many agents at the same time. This library uses the word harness for both.

## What a harness does
For each task, the harness does these steps:
1. It reads the task from the task list.
2. It creates an isolated workspace for the task.
3. It gives the task to a headless agent.
4. It runs the tests in the workspace.
5. It keeps the result if the tests pass.
6. It reports the result of each task.

## What happens when tests fail
If the tests fail, the harness retries the task once. It gives the agent the output of the failed tests. If the second run also fails, the harness marks the task as failed. It does not retry again. It reports the failure.

## Task dependencies
A task can depend on other tasks. The harness respects the dependencies. It starts a task only after all the tasks it depends on have passed. Tasks with no dependency between them can run in parallel.
