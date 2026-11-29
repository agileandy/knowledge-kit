"""App configuration, from config.json.

Keys (all optional):
  agent_command  list of strings. The command that runs your AI agent in headless mode.
                 "{python}" becomes the Python that runs the app.
                 "{prompt}" becomes the prompt. With no "{prompt}", the prompt goes to standard input.
  agent_timeout  seconds to wait for the agent (default 120)
  data_dir       folder for the app data (default "data")
  library_dir    folder for your documents (default "library")
  port           web server port (default 8000)
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

FAKE_AGENT = ["{python}", "-m", "kit.testing.fake_agent"]


@dataclass
class Config:
    data_dir: Path = Path("data")
    library_dir: Path = Path("library")
    agent_command: list[str] = field(default_factory=lambda: list(FAKE_AGENT))
    agent_timeout: float = 120
    port: int = 8000
    extra: dict = field(default_factory=dict)

    def command_for(self, prompt: str) -> tuple[list[str], str | None]:
        """Return the agent command for a prompt, and the text for standard input (or None)."""
        command = [part.replace("{python}", sys.executable) for part in self.agent_command]
        if any("{prompt}" in part for part in command):
            return [part.replace("{prompt}", prompt) for part in command], None
        return command, prompt


def load_config(path: str | Path = "config.json") -> Config:
    """Read config.json. A missing file gives the defaults. Relative folders are relative to the file."""
    path = Path(path)
    values = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
    base = path.resolve().parent
    known = {"data_dir", "library_dir", "agent_command", "agent_timeout", "port"}
    return Config(
        data_dir=base / values.get("data_dir", "data"),
        library_dir=base / values.get("library_dir", "library"),
        agent_command=list(values.get("agent_command", FAKE_AGENT)),
        agent_timeout=float(values.get("agent_timeout", 120)),
        port=int(values.get("port", 8000)),
        extra={key: value for key, value in values.items() if key not in known},
    )
