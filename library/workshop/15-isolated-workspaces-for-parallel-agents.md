# Isolated Workspaces for Parallel Agents

## Why a workspace must be isolated
If two agents edit the same folder, they can overwrite the files of each other. Give each agent its own workspace. A workspace is a separate copy of the project folder.

## Git worktrees
A Git worktree is a second working folder for the same repository. Each worktree has its own branch. The command `git worktree add` creates one:

```bash
git worktree add ../kk-C06 -b C06
```

The Git documentation has the details: https://git-scm.com/docs/git-worktree All worktrees share the same Git history, so a worktree is fast and small.

## Independent tasks
Parallel agents work well only on independent tasks. Two tasks are independent when they change different files and neither task needs the result of the other. If task B needs the result of task A, run task A first. Before you start two agents, ask: do the two tasks change the same file?

## Merge conflicts
A merge conflict happens when two branches change the same lines. To reduce conflicts:
- Give each agent a different part of the code.
- Keep each task small.
- Merge each branch as soon as its tests pass.
- Merge one branch at a time and run the tests after each merge.
