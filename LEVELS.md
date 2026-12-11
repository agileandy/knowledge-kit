# The 8 levels: workbook

> **Read this workbook in the preview of your IDE.** The preview shows the tables and the code blocks clearly. The links between the pages work in the preview.
>
> - **VS Code or Cursor:** open `LEVELS.md`. Press `Cmd+Shift+V` on macOS, or `Ctrl+Shift+V` on Windows and Linux. Select a link to go to that page.
> - **A JetBrains IDE:** open `LEVELS.md`. Select the "Preview" icon at the top right of the editor.
> - **No IDE:** read the workbook on GitHub: <https://github.com/agileandy/knowledge-kit/blob/main/LEVELS.md>

This workbook is the handout for the workshop. Each level has its own page. Use the page during the workshop for the steps and the commands. Use it after the workshop for the exercises.

The levels come from Steve Yegge's eight stages in "Welcome to Gas Town" (January 2026). The signals, the problems and the exercises are this workshop's additions.

Go up one level, not seven. If you skip a level, you automate a process that does not work. You cannot scale what you cannot optimise.

## Contents

**Before you start**

- [The tools](workbook/tools.md): install these before the workshop.
- [Start your app](workbook/start.md): the first 4 minutes of the workshop.
- [In the loop, out of the loop](workbook/loop.md): the idea behind the 8 levels.

**The levels**

| Level | Name | Where | Loop | You and the agent | Cards |
|---|---|---|---|---|---|
| [L1](workbook/L1.md) | Completions and chat | IDE | In | No agent. You integrate. | C01 |
| [L2](workbook/L2.md) | Agent in the IDE, approvals on | IDE | In | 1 agent. You approve each action. | C02 |
| [L3](workbook/L3.md) | Agent in the IDE, rules approve | IDE | In | 1 agent. Rules approve. | C03 |
| [L4](workbook/L4.md) | The wide agent | IDE | In | 1 agent. You review diffs. | C04 |
| [L5](workbook/L5.md) | One CLI agent | Terminal | In | 1 agent. No IDE. | C05 |
| [L6](workbook/L6.md) | Up to 5 agents | Terminal | Out | Agents in parallel. | C06 to C08 |
| [L7](workbook/L7.md) | 10+ agents by hand | Orchestrator | Out | You dispatch the agents. Then one agent dispatches them. | C09 to C18, C41 to C50 |
| [L8](workbook/L8.md) | Your own orchestrator | Orchestrator | Out | A harness dispatches the agents. | C19 to C26 |

**After the workshop**

- [Three things to start tomorrow](workbook/after.md), and questions for a team lead.
- [The advanced backlog](workbook/ADVANCED_BACKLOG.md): 15 more cards, for example real embeddings, a local model and a concept graph. These cards are not part of the workshop build.

## How to read a level page

Each level page has the same parts:

- **In the workshop:** the steps, in the same order as the slide. Copy each command from its code block.
- **Move up when:** the signal that you are ready for the next level.
- **Watch for:** the problems that people find at that level.
- **Try after the workshop:** exercises for the week after the workshop, on this app or on your own repo.

The examples name more than one tool. Find the equivalent in your own tool. Tool options change often, so check each option in your tool's documentation. This workbook was checked on 2026-12-10.

On macOS and Linux, if you have no `python` command, use `python3` in each command, brief and rule.
