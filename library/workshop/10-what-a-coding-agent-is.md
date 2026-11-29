# What a Coding Agent Is

## Definition
A coding agent is a program that uses a language model to complete a coding task. The agent does not only write text. It uses tools to act on a project.

## What an agent does
An agent does four main jobs:
- It reads files in the project.
- It runs commands, such as a test run or a build.
- It edits code and saves the changes.
- It loops until the task is done or until it reaches a limit.

## The loop
The agent repeats a cycle. First it reads the task and the files. Then it selects an action and runs it with a tool. Then it reads the result of the action. If the task is not done, it selects the next action. The loop stops when the agent decides that the task is complete or when a time limit ends the run.

## What an agent does not do
An agent does not know your intent unless you write it. It can make an error and it can invent a fact. Use tests and a diff review to check the work of the agent.
