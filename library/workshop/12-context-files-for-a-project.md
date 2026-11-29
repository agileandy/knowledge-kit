# Context Files for a Project

## What a context file is
A context file is a text file in the project. The agent reads it at the start of each run. It gives the agent the facts that the agent cannot learn from one task description.

## What to put in it
Write short and exact facts:
- The goal of the project in 2 or 3 sentences.
- The commands to build, to run and to test the project.
- The folder layout and the purpose of each main folder.
- The coding rules, such as the naming style and the formatter.
- The things the agent must not do, such as "do not edit the generated files".

## What to leave out
Do not put long documents in the file. Do not copy code that the agent can read in the project. Do not put secrets in the file.

## How to maintain it
Keep the file short, for example under 100 lines. When the agent makes the same error two times, add a rule to the file. Remove a rule that is no longer true. Commit the file to Git so that all agents use the same version.
