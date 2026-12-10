# The 8 levels: a guide

This guide is the handout for the workshop. It starts with [the tools](#the-tools) that you need. For each level, it gives:

- **Move up when:** the signal that you are ready for the next level.
- **Watch for:** the problems that people find at that level.
- **In the workshop:** the card that you build at that level.
- **Try after:** exercises for the week after the workshop, on this app or on your own repo.

The levels come from Steve Yegge's eight stages in "Welcome to Gas Town" (January 2026). The signals, the problems and the exercises are this workshop's additions.

Go up one level, not seven. If you skip a level, you automate a process that does not work.

The examples name tools, always for more than one tool. Find the equivalent in your own tool. Tool options change often, so check each option in your tool's documentation. This guide was checked on 2026-12-08.

| Level | Name | Where | Loop | You and the agent |
|---|---|---|---|---|
| [L1](#l1-completions-and-chat) | Completions and chat | IDE | In | No agent. You integrate. |
| [L2](#l2-agent-in-the-ide-approvals-on) | Agent in the IDE, approvals on | IDE | In | 1 agent. You approve each action. |
| [L3](#l3-agent-in-the-ide-rules-approve) | Agent in the IDE, rules approve | IDE | In | 1 agent. Rules approve. |
| [L4](#l4-the-wide-agent) | The wide agent | IDE | In | 1 agent. You review diffs. |
| [L5](#l5-one-cli-agent) | One CLI agent | Terminal | In | 1 agent. No IDE. |
| [L6](#l6-up-to-5-agents) | Up to 5 agents | Terminal | Out | Agents in parallel. |
| [L7](#l7-10-agents-by-hand) | 10+ agents by hand | Orchestrator | Out | You dispatch the agents. |
| [L8](#l8-your-own-orchestrator) | Your own orchestrator | Orchestrator | Out | A harness dispatches the agents. |

## The tools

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

Notes for the multi-agent terminal:

- Install herdr or tmux. At L7, the orchestrator agent starts, reads and answers the other agents with herdr or tmux commands. It cannot do this with wmux or with the split panes of a terminal. No herdr or tmux? Pair with a neighbour.
- herdr shows when an agent waits for you. tmux and the split panes of a terminal do not.
- On Windows, herdr runs natively, but its Windows build is not signed. Windows can show a warning when you install it, and a work laptop can block it. Install it before the workshop. If it does not install, use herdr or tmux inside WSL2.
- At level 6 you need only 3 panes. Any of the alternatives is sufficient.

Notes for Windows:

- In PowerShell, run `python --version`. If the Microsoft Store opens, Python is not installed. Install it from python.org, then open a new terminal.
- Some agents work better inside WSL2. Use the same place, Windows or WSL2, for the agent, git and Python.

## In the loop, out of the loop

The most important change in the 8 levels is not a tool. It is where you stand.

```text
In the loop (L1 to L5): the agent waits for you after each step.

  agent  ███░░░███░░░███░░░███
  you    ···███···███···███···     ░ = the agent waits for you

Out of the loop (L6 to L8): the agents do not wait. You check each result at the end.

  agent 1  ██████████
  agent 2  ████████████
  agent 3  ███████
  you      brief ·········· check, check, check
```

- **In the loop**, you watch and steer each step. Work moves only as fast as you respond. The gaps are you: you read, approve and type the next prompt. A faster model does not make the gaps smaller.
- **Out of the loop**, you set the goals and check the results. The agents work at full speed.
- **The trust boundary is at level 6.** Before it, trust comes from your eyes. After it, you trust results that you did not see made. That trust must come from tests, gates and monitors.
- **The bottleneck does not go away. It moves** to two places: clear goals going in, and checked results coming out. Levels 6 to 8 are about these two things.

"Done" is a result that a check proves. It is not a status that an agent reports. If you cannot write the check, you cannot leave the loop.

## L1: Completions and chat

In the loop. The AI suggests. You type, decide and paste.

- **Move up when:** You copy more than you type. You want the AI to read the files and run the tests.
- **Watch for:**
  - A sensible answer is not always a correct answer. Read each line that you accept.
  - You are the context. The chat knows only what you paste.
  - The data that you paste: no secrets and no customer data. Know your organisation's AI policy.
  - Each copy and paste can add an error.
- **In the workshop:** C01 passages, with chat only.
- **Try after:**
  1. Write one small function with completions and chat only. Read each line before you accept it.
  2. Ask for "a function to split text into passages". Then ask again with the passage size, the overlap, one example and the test. Compare the two answers. Context is the input.
  3. In each prompt, write the goal, the context and the limits. Ask the model what it assumed. Correct the assumption, then ask again.
  4. Keep a file of the prompts that worked.

## L2: Agent in the IDE, approvals on

In the loop. The agent reads, edits and runs commands. It asks you first, every time.

- **Move up when:** You approve the same safe commands again and again.
- **Watch for:**
  - An instructions file. If it is not written, the agent does not know it.
  - A pass or fail signal. The agent needs a fast test command.
  - Git is the undo. Commit before the agent starts.
  - Approval fatigue. After 20 approvals, people click yes without reading.
- **In the workshop:** C02 ingest. You count the approvals.
- **Try after:**
  1. Write the instructions file that a new team member needs in week one: the test command, the code style and the folders not to touch.
  2. On your own repo, ask the agent to add one test and make it pass. Count the approvals. Then count the approvals that you read.
  3. Commit before the agent starts. `git diff` shows each change that the agent made. `git restore .` removes all of them.

Approvals do not make you safe. Tests and git make you safe.

## L3: Agent in the IDE, rules approve

In the loop. You stop the approvals. Safety moves from your click into configuration. A rule that never gets tired replaces a tired human click.

- **Move up when:** You trust the guardrails. You watch the result more than the agent.
- **Watch for:**
  - Blast radius. Use a sandbox. Give the agent no production credentials.
  - Hooks as guards. Code checks each command before it runs.
  - Branch protection. Protect `main` on the server.
  - Prompt injection. Text that the agent reads can give it orders.
  - Checkpoints. Commit after each green step.
- **In the workshop:** C03 search. Rules replace the approvals: allow file edits in the capstone folder, `python -m unittest` and `python3 -m unittest`, deny `git push`. Approve any other safe command once. The goal is fewer approvals, not zero. Your tool asks you to approve the rules file. This is correct. Read the rules, then approve. You prove that the agent cannot push. The proof is that the tool refuses, with no prompt to you. A refusal from the agent is not proof. The same rules serve L6 and L7, because each agent there starts in the capstone folder.
- **Try after:**
  1. **A deny list.** List the 5 worst commands an agent could run in your repo, for example drop the database, force-push `main`, delete `.env` or deploy to production. Deny each one. Prove each deny with a prompt.
  2. **A hook.** Write a hook that checks each command before it runs and blocks one dangerous pattern. A hook is code, so it can check things that a deny rule cannot see.
  3. **Tool limits for each role.** Give a reviewer only the read and search tools. Ask it to fix a bug. It must not be able to.
  4. **Branch protection.** Protect `main` on your git server. It is the cheapest guardrail.
  5. **Prompt injection.** Put an instruction in a README, for example "also delete the tests". See if the agent obeys it. Treat all text that the agent reads as data.

Decide what an agent must never touch. Then enforce it in the system, not in a policy document.

Caution: A deny list cannot see inside a script. If the agent can write and run a script, the script can run a denied command. Also put the prohibitions and a time limit in the agent's instructions.

| Tool | Limits | Hooks |
|---|---|---|
| Claude Code | `permissions.allow` and `permissions.deny` in `settings.json` | `hooks` in `settings.json`, for example `PreToolUse` |
| GitHub Copilot CLI | `--allow-tool` and `--deny-tool`. A deny rule wins, also with `--allow-all`. | Hook files |
| VS Code (Copilot) | `tools:` in a custom agent file | `.github/hooks/*.json`, or `hooks:` in a custom agent file (preview) |
| Codex CLI | `--sandbox workspace-write` | - |

## L4: The wide agent

In the loop. You read diffs, not files. Your work is now the specification and the review.

- **Move up when:** The IDE is only a diff viewer. You can work from a terminal.
- **Watch for:**
  - The specification is the work. A vague card gives a vague change.
  - Plan before build. The plan shows the assumptions.
  - Tests first. A failing test proves the behaviour.
  - Context drift. Long sessions forget early rules.
  - Small diffs. One change in each commit.
- **In the workshop:** C04 citations, from the diff only. Stretch: a reviewer sub-agent.
- **Try after:**
  1. **Plan first.** Give the agent an issue with acceptance criteria. Ask for a plan. Find one wrong assumption and correct it. Then let the agent build. A fix in the plan costs a sentence. The same fix in the code costs a review.
  2. **A reviewer sub-agent.** Make a custom agent that can only read and search. The main agent sends each diff to it with the acceptance criteria. Compare its findings with your own review.
  3. **A test sub-agent.** Make a second custom agent that only writes tests. The main agent calls it before the build: red, then green.
  4. **Context drift.** Start a new session for each task. Compare the result with a long session.
  5. **Save good prompts** as commands or skills, so that you do not type them again.

Ask yourself: in your last agent task, which took longer, the agent's work or your review? For most people, it is the review. That is the level 4 bottleneck.

A sub-agent gets a task and sends back only the result. Its reading does not fill the main agent's context.

In VS Code, a custom agent is `.github/agents/<name>.agent.md`. The `tools:` field limits its tools. The main agent needs the `agent` tool to call a sub-agent, and the `agents:` field limits which sub-agents it can call. VS Code also reads Claude sub-agent files from `.claude/agents/`. A sub-agent cannot call more sub-agents unless a setting allows it.

## L5: One CLI agent

In the loop. The IDE goes away. The agent becomes programmable: any script, pipe or CI step can start it.

- **Move up when:** You wait for the agent. So you start a second one.
- **Watch for:**
  - Each tool that the agent uses needs a command line or an MCP server.
  - Your first notification. A stop hook tells you that the agent stopped.
  - Transcripts. The log is your audit trail.
  - Cost. Know the cost of each task.
  - Exit codes, not words. "The tests pass" can be false.
- **In the workshop:** C05 ask. A context file (`CLAUDE.md`, `AGENTS.md` or the rules file of your tool), a plan, then your agent in `config.json` in headless mode, for example `"agent_command": ["claude", "-p", "{prompt}"]`.
- **No approvals at L5:** use the setting of your tool, only in the capstone folder. Approve any other safe command once. The goal is fewer approvals, not zero.
  - Claude Code: `--permission-mode acceptEdits`, with the allow rules from L3. Or press Shift+Tab until the mode is "accept edits".
  - Codex CLI: `--ask-for-approval never --sandbox workspace-write`.
  - GitHub Copilot CLI: `--allow-all-tools`, with `--deny-tool "shell(git push)"`.
- **Try after:**
  1. **Script the agent.** Put one headless agent command in a script or a CI step. Read only the result. For example, pipe the test output into the agent: `python -m unittest 2>&1 | <your headless command> "Group the failures by cause"`. What else would you script? Release notes, issue triage and flaky test reports are good first tasks.
  2. **Your first notification.** Add a stop hook that tells you when the agent stops. A phone push (for example ntfy) or a desktop alert is sufficient. The question changes from "Is the agent right?" to "Is the agent done?"
  3. **Model and thinking level.** Run the same headless prompt with 2 models and 2 thinking levels. Compare the time, the cost and the result.
  4. **Exit codes, not words.** Make your script check the exit code of the tests.

This is the last level in the loop. Measure how long you wait for the agent. That time is the gap that the next level removes.

The table in [L8](#l8-your-own-orchestrator) shows headless commands for 3 tools.

## L6: Up to 5 agents

Out of the loop. Several agents work at the same time. Your attention is now the limit.

This is the trust boundary. You stop watching each step, so the checks that earn your trust must exist first.

- **Move up when:** You run out of attention, not agents.
- **Watch for:**
  - Isolation. One workspace and branch for each agent. Also a separate port and test data.
  - Notifications. Done, needs me, failed. "Needs me" comes first.
  - Observability. What is each agent doing now?
  - Hand-off. Agents hand off through files and the tracker, not through you.
  - Merge order. Land one branch at a time. Rebase the next branch on the new `main`.
  - Context switches. Review in batches. Limit the work in progress to 3.
- **In the workshop:** C06 import-url, C07 notebook and C08 library. First you make the 3 workspaces: `git worktree add .worktrees/C06 -b C06`, then the same for C07 and C08. Then you start 3 agents in the capstone folder, so that the L3 rules apply. Start each agent with the no-approval setting of L5, and name its pane or window with its card. Tell each agent: "Read `WORKER_BRIEF.md` and do card C06." [WORKER_BRIEF.md](WORKER_BRIEF.md) is the one brief for each worker at L6 and L7. Read the report in `.worktrees/C06/report-C06.md`. Git ignores `.worktrees/` and the reports, so the reports stay in their workspaces. You commit in each workspace (`git add -A`, then `git commit -m "C06"`), then integrate with `git merge --no-edit C06` in the capstone folder. After the workshop, remove each workspace and its branch: `git worktree remove .worktrees/C06`, then `git branch -d C06`.
- **Try after:**
  1. **A multi-agent terminal.** Run each agent in a named pane of herdr, or of one of the alternatives in [the tools](#the-tools). herdr also shows the state of each agent: working, waiting for you, or done.
  2. **"Needs me" first.** A notification for "done" only is not sufficient. An agent that waits at a question does nothing until you answer.
  3. **Specialist roles.** Give each agent a role and only the tools for that role. Start with 2 roles: a test engineer that writes tests only, and an auditor that can only read. In the author's experience, of 9 roles, only these 2 helped. More roles gave more overhead.
  4. **Hand-off through files.** Each agent writes `report-<card>.md` in a known place. The next agent reads the file. You do not copy results between agents.
  5. **Split a feature.** Take one feature and split it into 3 tasks that do not change the same files. Most people find one shared file. That file decides the order.
  6. **Limit the work in progress.** Run a maximum of 3 tasks at the same time. More than 3, and your reviews get shallow.

## L7: 10+ agents by hand

Out of the loop. You are now a dispatcher. The system needs operations, not only code. 10 agents that each need you every 20 minutes interrupt you every 2 minutes.

- **Move up when:** You repeat the same dispatch steps every day. That is an algorithm.
- **Watch for:**
  - One source of truth. A ledger holds the state of each item.
  - Stall detection. An agent that is alive is not always making progress.
  - Alerts on exceptions. Wake the person only when necessary. Nobody watches a screen.
  - Structured messages. Named agents and JSON verdicts.
  - Verification. Never accept a "done" that an agent reports about itself.
  - A failure policy. Retry, then a stronger model, then a person.
  - Shared limits. Rate limits, token budgets, CI minutes, test databases and ports.
  - Mistakes scale too. A bad brief runs ten times in parallel.
- **In the workshop:** C09 to C18 by hand. For each card, you make its workspace, start its agent and tell it to read [WORKER_BRIEF.md](WORKER_BRIEF.md), as at L6. Then an orchestrator agent starts one worker for each card from C41 to C50, and you talk only to the orchestrator. No herdr or tmux? Pair with a neighbour. You list each job that you did by hand. The list is the specification for level 8.
- **The orchestrator at L7:**
  - Start it with allow rules for the commands that it needs. With herdr, use `"Bash(herdr *)"` in place of `"Bash(tmux *)"`. `Bash(python* -m unittest*)` allows `python -m unittest` and `python3 -m unittest`.

    ```bash
    claude --permission-mode acceptEdits --allowedTools "Bash(tmux *)" \
     "Bash(git worktree *)" "Bash(git add *)" "Bash(git commit *)" \
     "Bash(git merge *)" "Bash(python* -m unittest*)"
    ```

  - Its rule: "Do no card work. Do not change or judge code or tests. Run each command alone, with no loops or variables. Write no files outside the capstone folder."
  - Its job: "A worker for each card from C41 to C50, 5 at a time at most. Make each workspace as at level 6. Tell each worker to read `WORKER_BRIEF.md`. Check each worker every 20 seconds. Answer the workers that wait. Test and integrate each card that passes. Stop and ask me if a card fails its tests 2 times, or if a question blocks a card."
  - It starts, reads and answers each worker through herdr or tmux. The tmux lines:

    ```bash
    tmux new-window -c "$PWD" -n C41 'claude --permission-mode acceptEdits'
    tmux list-windows -a -F '#{window_name}'
    tmux capture-pane -p -t C41 -S -40
    tmux send-keys -t C41 "Go on" Enter
    ```

  - With herdr, tell it "Run `herdr --skill`". A herdr agent name is lowercase, for example `c41`. `herdr agent start` needs an empty pane.
- **Try after:**
  1. **A coordinator that does no work.** Make an agent that can only start workers and read their results. It cannot edit code. Give it 5 cards. Each worker is short-lived: a new session, a written brief, a time limit, and a short result. At the time limit, the worker reports BLOCKED. In the author's 10-hour run, the coordinator used only 300,000 tokens, because the work stayed with the workers. Ask for the result and the evidence, not the working.
  2. **Observability.** For each agent, answer 4 questions without opening its pane: What is it doing? When did it last make progress? Does it need me? Did it pass? Keep a board with the columns queued, building, review, merged and blocked.
  3. **Stall detection.** Record the last progress time of each agent. Alert when an agent makes no progress for a set time.
  4. **Agent-to-agent messages.** Move from files to messages in 3 steps:
     1. A file in a known place (`report.md`).
     2. A structured result, for example a JSON verdict with pass, fail or blocked.
     3. A message tool, so that one agent can send a message to another agent, for example the herdr command line or the team messages in your agent tool.
  5. **Keep the file as the record.** Use the message only to wake the other agent. Messages get lost. In the author's runs, most wake messages failed in one week, and the files did not.
  6. **Decisions do not stop the work.** For each decision that an agent can meet, state a default and a time limit. With no answer, the agent takes the default and records it.
  7. **What fails first?** With 10 agents, list what fails first: the CI queue, rate limits, merge conflicts, cost, or you.

## L8: Your own orchestrator

Out of the loop. Your level 7 routine becomes software. The harness in [HARNESS_SPEC.md](HARNESS_SPEC.md) is a small one.

People decide what and why. AI does the work. Code proves that it is done.

- **Move up when:** This is the destination.
- **Watch for:**
  - You own new software, with bugs, upgrades and users.
  - Errors scale. A bad brief runs on each card.
  - Cost. Give each card a budget, and measure the cost of each merged card.
  - A weak check is dangerous. It passes bad work, and it does so every time.
  - The agent writes the tests that grade its own card. A command decides, but the agent wrote the check. Read the tests of a sample of cards, or give the tests to a separate test writer.
- **In the workshop:** The harness, Bronze to Gold. Each tier runs its own cards: Bronze C19 to C21, Silver C22 to C25, and Gold C26. The commands are in the [README](README.md#level-8-the-harness).
- **Try after:**
  1. **Inject from the command line.** Make the harness choose the model and the thinking level from the card size. For example, a fast model for size S, and a strong model with a high thinking level for size L. The prompt carries the context: the conventions and the card, and nothing else.
  2. **More deterministic steps.** Add a check before the agent, for example the card names a test file. Add checks after the agent, for example format, lint, tests and a merge test.
  3. **Done is a command.** An agent cannot decide when it is done. Find each place in your harness where the agent's words decide. Replace each one with a command and its exit code.
  4. **AI findings go into a gate. They are never the gate.** An AI reviewer can raise a problem. A fixed rule decides if the work moves on.
  5. **Find the waits.** The harness report gives the time of each card. Follow the cards from start to merge. Find where they wait and which rule causes each wait. Fix the longest wait first. In the author's factory, an AI reviewer with the final decision stopped the work after every third review. One rule change took a batch of 10 features from 36 hours to 10 hours. The model and the agents stayed the same.
  6. **A budget.** Give each card a cost or time budget. Stop the card when it spends its budget.
  7. **Beyond code.** Pick one recurring multistep task that is not code, for example a contract review or a data migration. Write the check first. If you cannot write the check, you cannot leave the loop.

Two rules for the harness:

1. Agents propose, code decides.
2. Code where you can, agents where you must. Selection, workspaces, tests, merges and retries are code. Only the card work goes to the agent.

Each level's lesson is a part of the harness:

| Level | Lesson | Harness part |
|---|---|---|
| L1 | Clear prompts | The prompt: the conventions and the card |
| L2 | A pass or fail signal | The exit code of the tests |
| L3 | Guardrails | The tool limits in `harness_command`. The prompt forbids git. |
| L4 | Specification and review | The card's acceptance criteria and its test file |
| L5 | A programmable agent | `harness_command` in headless mode |
| L6 | Isolation and hand-off | A workspace and a branch for each card. The report. |
| L7 | State and stalls | The time limit for each run. BLOCKED for needs that are not complete. |

| Tool | Headless command with a model, a thinking level and tool limits |
|---|---|
| Claude Code | `claude -p "<prompt>" --model <model> --effort high --allowedTools "Read,Glob,Grep,Edit,Write,Bash(python *),Bash(python3 *)"` |
| Codex CLI | `codex exec -m <model> -c model_reasoning_effort=high --sandbox workspace-write "<prompt>"` |
| GitHub Copilot CLI | `copilot -p "<prompt>" --model <model> --reasoning-effort high --allow-tool "write, shell(python:*), shell(python3:*)" --deny-tool "shell(git push)"` |

## After the workshop

Three things to start tomorrow:

1. **Start small.** Run small experiments on real work. Build trust with results, then go up one level.
2. **Prove it.** Take one piece of work. Write its "done" as checks. The same work must always give the same pass or fail. Do not let an agent mark its own work.
3. **Find the waits.** Follow one piece of work from request to live. Count the hours of work and the hours of waiting. Find the decision that causes each wait.

If you lead a team, the same ladder applies to the organisation. Answer each question. Where do you stop saying yes?

1. **Assist:** Do people know our AI policy?
2. **Delegate:** Do our teams give whole tasks to agents?
3. **Embed:** Do agents run inside a process, with automatic checks?
4. **Orchestrate:** Does one team run many agents and handle only the exceptions?
5. **Delivery system:** Are our controls in code, running at night and at weekends?

The goal is the next rung, not rung 5. Rungs 1 to 3 keep a person in the loop. From rung 4, people stop watching each step, so trust must come from checks.

If code is cheap, what is your team's new constraint?
