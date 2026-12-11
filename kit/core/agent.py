"""Card C05: run the AI agent command from config.json in headless mode. See BACKLOG.md."""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

import kit

PROJECT_DIR = Path(kit.__file__).resolve().parent.parent


class AgentError(Exception):
    """The agent failed, did not reply, or did not finish before the time limit."""


def run_agent(config, prompt: str) -> str:
    """Run the agent with the prompt and return its reply.

    The agent runs in an empty temporary folder, so that it does not work on the project files.
    PYTHONPATH has the project folder, so that `python -m kit.testing.fake_agent` works there.
    """
    command, stdin = config.command_for(prompt)
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(PROJECT_DIR), env.get("PYTHONPATH")]))

    with tempfile.TemporaryDirectory(prefix="kit-agent-") as folder:
        try:
            result = subprocess.run(
                command,
                input=stdin,
                capture_output=True,
                text=True,
                timeout=config.agent_timeout,
                cwd=folder,
                env=env,
            )
        except subprocess.TimeoutExpired as error:
            raise AgentError(f"The agent did not reply in {config.agent_timeout:g} seconds.") from error
        except OSError as error:
            raise AgentError(f"The agent command did not start: {error}") from error

    if result.returncode != 0:
        detail = result.stderr.strip()[:500]
        raise AgentError(f"The agent failed with exit code {result.returncode}. {detail}".strip())
    reply = result.stdout.strip()
    if not reply:
        raise AgentError("The agent gave an empty reply.")
    return reply
