"""Card C05 ask: run the AI agent in headless mode. See BACKLOG.md."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class AgentError(Exception):
    """The agent did not give a reply."""


def run_agent(config, prompt: str) -> str:
    """Send the prompt to the agent command in the configuration. Return the reply text.

    The agent runs in an empty temporary folder, so that it does not work on the project files.
    """
    command, stdin = config.command_for(prompt)
    path = os.pathsep.join(filter(None, [str(PROJECT_ROOT), os.environ.get("PYTHONPATH")]))
    with tempfile.TemporaryDirectory(prefix="kit-agent-") as folder:
        try:
            result = subprocess.run(
                command,
                input=stdin if stdin is not None else "",
                capture_output=True,
                text=True,
                cwd=folder,
                timeout=config.agent_timeout,
                env={**os.environ, "PYTHONPATH": path},
            )
        except FileNotFoundError as error:
            raise AgentError(f"The agent command was not found: {command[0]}. Check agent_command.") from error
        except subprocess.TimeoutExpired as error:
            raise AgentError(f"The agent did not reply in {config.agent_timeout:g} seconds.") from error
    if result.returncode != 0:
        detail = result.stderr.strip()[-500:]
        raise AgentError(f"The agent failed with exit code {result.returncode}. {detail}".strip())
    reply = result.stdout.strip()
    if not reply:
        raise AgentError("The agent gave an empty reply.")
    return reply
