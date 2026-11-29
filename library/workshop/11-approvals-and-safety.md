# Approvals and Safety

## What an approval is
An approval is a permission that the developer gives before an agent runs a tool. At levels 1 and 2 the developer gives most approvals by hand. At level 3 and above the approvals are off.

## The safety net
If approvals are off, use a safety net. The safety net has two parts:
- Version control. Git keeps each earlier state of the code, so the developer can restore it.
- Tests. A test run shows quickly when the agent breaks the behavior of the code.

## Rules for safe work
1. Restrict the automatic approvals to one project folder.
2. Do not give the agent access to secrets or to other projects.
3. Save a version in Git before each run.
4. Run the tests after each run.
5. Read the diff before you merge it.

## Why a folder limit matters
An agent can run a command that deletes or changes many files. A folder limit keeps the damage inside one project. A saved version lets the developer undo the damage with one command.
