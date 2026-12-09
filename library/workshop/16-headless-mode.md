# Headless Mode

## What headless mode is
In headless mode the agent runs with no interactive input. A script starts the agent and gives it a prompt. The agent works alone and then exits. No person types in a terminal while it runs.

## Why use it
A script can start many agents. A script can also start an agent at a fixed time or after an event. Headless mode is the base of a harness, because the harness must start agents with code.

## What a script must do
1. Pass the prompt to the agent as an argument or as a file.
2. Set a time limit. Stop the agent if it runs too long.
3. Capture the output of the agent in a file.
4. Read the exit code of the agent to find if the run failed.
5. Run each agent in its own workspace.

## Example in Python
A Python script can call the `subprocess.run` function. Set the `timeout` argument, for example to 600 seconds. Set `capture_output=True` to keep the output. If the timeout ends, Python raises an error and the script must handle it.

```python
result = subprocess.run(command, timeout=600, capture_output=True, text=True)
if result.returncode != 0:
    print("The agent failed")
```

## Example command
```bash
claude -p "Group the test failures by cause" --model sonnet
```
