[Contents](../LEVELS.md) · [Next: Start your app →](start.md)

# The tools

Install these tools before the workshop. Each row has a recommended tool and an alternative. Use the tools that you already know, if they do the same job.

| Tool | Job | Recommended | Alternative | Levels |
|---|---|---|---|---|
| An AI subscription | Gives you a coding agent in the IDE and in the terminal. The plan must include a command-line agent that can run in headless mode. | Claude Pro or Max (Claude Code), ChatGPT Plus or Pro (Codex), or GitHub Copilot (Copilot CLI) | A local model, for example through OpenCode, on a laptop with a strong GPU or a lot of memory | All |
| A GitHub account | Gets the capstone, and gives branch protection for your own repos | A free GitHub account | Any git server for your own repos | Start, L3 |
| git | Undo, versions, and a separate workspace for each agent | git from git-scm.com, or from your package manager | - | L2 to L8 |
| Python 3.10 or later | Runs the capstone and the harness | python.org, or `uv python install 3.12` | - | All |
| An IDE with an agent | Levels 1 to 4 happen in the IDE | VS Code, with the extension for your subscription: GitHub Copilot, Claude Code or Codex | Cursor, or a JetBrains IDE with an agent | L1 to L4 |
| A command-line agent | Levels 5 to 8 happen in the terminal. The harness starts it in headless mode. | The agent of your subscription: Claude Code, Codex CLI or Copilot CLI | OpenCode, for local models | L5 to L8 |
| A terminal | Runs the agents, the app and the tests | macOS: Ghostty, iTerm2 or Terminal. Windows: Windows Terminal with PowerShell 7. Linux: your usual terminal. | - | L5 to L8 |
| A multi-agent terminal | One named pane for each agent, with the state of each agent: working, waiting for you, or done | herdr, on macOS, Linux and Windows. Required: herdr or tmux. | tmux (macOS, Linux and WSL). At L6 only: wmux (Windows), or the split panes of your terminal | L6, L7 |

## The multi-agent terminal

- Install herdr or tmux. At L7, the orchestrator agent starts, reads and answers the other agents with herdr or tmux commands. It cannot do this with wmux or with the split panes of a terminal. No herdr or tmux? Pair with a neighbour.
- herdr shows when an agent waits for you. tmux and the split panes of a terminal do not.
- On Windows, herdr runs natively, but its Windows build is not signed. Windows can show a warning when you install it, and a work laptop can block it. Install it before the workshop. If it does not install, use herdr or tmux inside WSL2.
- At level 6 you need only 3 panes. Any of the alternatives is sufficient.

## Windows

1. In PowerShell, check Python:

   ```powershell
   python --version
   ```

2. If the Microsoft Store opens, Python is not installed. Install it from python.org, then open a new terminal.

Some agents work better inside WSL2. Use the same place, Windows or WSL2, for the agent, git and Python.

## Check your tools

Run each command. Each one must print a version or a help text, not "command not found".

```bash
git --version
python --version
claude --version      # or: codex --version, or: copilot --version
tmux -V               # or: herdr --help
```

---

[Contents](../LEVELS.md) · [Next: Start your app →](start.md)
