[← Previous: Level 8](L8.md) · [Contents](../LEVELS.md)

# After the workshop

## Three things to start tomorrow

1. **Start small.** Run small experiments on real work. Build trust with results, then go up one level.
2. **Prove it.** Take one piece of work. Write its "done" as checks. The same work must always give the same pass or fail. Do not let an agent mark its own work.
3. **Find the waits.** Follow one piece of work from request to live. Count the hours of work and the hours of waiting. Find the decision that causes each wait.

## If you lead a team

The same ladder applies to the organisation. Answer each question. Where do you stop saying yes?

1. **Assist:** Do people know our AI policy?
2. **Delegate:** Do our teams give whole tasks to agents?
3. **Embed:** Do agents run inside a process, with automatic checks?
4. **Orchestrate:** Does one team run many agents and handle only the exceptions?
5. **Delivery system:** Are our controls in code, running at night and at weekends?

The goal is the next rung, not rung 5. Rungs 1 to 3 keep a person in the loop. From rung 4, people stop watching each step, so trust must come from checks.

If code is cheap, what is your team's new constraint?

## Go further

The [advanced backlog](ADVANCED_BACKLOG.md) has 15 more cards: real embeddings, a small local model, an agent that uses tools, and a concept graph in memory. These cards are not part of the workshop build. Use your harness on them: `python -m harness --backlog workbook/ADVANCED_BACKLOG.md`.

## Clean up the capstone

Remove each workspace and its branch. Do this for each card from level 6 and level 7. For one card:

```bash
git worktree remove .worktrees/C06
git branch -d C06
```

For all the cards at once, on macOS, Linux or WSL:

```bash
for w in .worktrees/*; do git worktree remove "$w" && git branch -d "${w#.worktrees/}"; done
```

`git branch -d` refuses a branch that is not merged. This is a safety check. Merge the card, or leave it.

---

[← Previous: Level 8](L8.md) · [Contents](../LEVELS.md)
