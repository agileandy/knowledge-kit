# Level 6: CLI, Multi-Agent, YOLO

## What it is
At level 6 the developer runs 3 to 5 agents at the same time. Each agent is a separate instance in the command-line interface (CLI). Approvals are off. Each agent works on its own task.

## What the developer does
The developer splits the work into independent tasks and starts one agent for each task. The developer gives each agent its own workspace. The developer switches between the terminals, reads the results and merges the changes.

## The limit
The developer must track every agent by hand. At 3 to 5 agents this work is possible. The developer must remember the task of each agent, check the output and solve merge conflicts. The developer moves to level 7 when the work needs more agents.

## Practical tip
Start with 2 agents and add one agent at a time. Choose tasks that touch different files. Give each agent a separate Git worktree so that the edits do not collide. A multi-agent terminal, for example [herdr](https://herdr.dev), shows each agent in a named pane.

## Checklist before you start
- [x] Choose tasks that touch different files.
- [ ] Commit your work.
- [ ] Make one worktree for each agent.
- [ ] Tell each agent where to write its report.
