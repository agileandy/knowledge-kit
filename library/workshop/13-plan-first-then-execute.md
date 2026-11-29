# Plan First, Then Execute

## The idea
Ask the agent to write a plan before it changes any code. Read the plan and correct it. Then ask the agent to execute the plan. This method is called plan first, then execute.

## Why it works
A plan is cheap to change. A wrong code change is costly to undo. The developer finds a wrong assumption in the plan before the agent writes code. The plan also gives the developer a list of steps to check.

## What a good plan contains
- The goal of the task in one sentence.
- The files that the agent will change.
- The steps in order.
- The tests that will show that the task is done.
- The risks and the open questions.

## Steps for the developer
1. Describe the task and ask for a plan. Tell the agent not to edit files.
2. Read the plan. Remove the steps that you do not want.
3. Save the plan as a file in the project.
4. Tell the agent to execute the plan step by step.
5. Run the tests when the agent finishes.
