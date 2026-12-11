[← Previous: The tools](tools.md) · [Contents](../LEVELS.md) · [Next: In the loop, out of the loop →](loop.md)

# Start your app

| Where | Time |
|---|---|
| Terminal | 4 min |

## In the workshop

**Goal:** start the app and run the tests.

1. Get the capstone and go into its folder. If you cloned it before today, run `git pull` in place of `git clone`.

   ```bash
   git clone https://github.com/agileandy/knowledge-kit
   cd knowledge-kit
   ```

2. Start the app. Then open http://localhost:8000 in your browser. The home page shows "0 documents".

   ```bash
   python -m kit
   ```

   If the port is in use, start it on another port:

   ```bash
   python -m kit --port 8001
   ```

3. In a second terminal, in the same folder, run the tests.

   ```bash
   python -m unittest
   ```

**Done when:** the app starts, and the tests show 6 errors. That is correct. Card C01 is your first card, at level 1.

## "Commit your work"

Each level starts with "Commit your work". It means these 2 commands. Use the card number of the level that you completed.

```bash
git add -A
git commit -m "C01"
```

If git says "nothing to commit", your work is already committed. Go on.

Git is the undo. If an agent makes a bad change, you go back to your last commit.

## If a command does not work

- **No `python` on macOS or Linux?** Use `python3`. Then use `python3` in each brief and each rule too.
- **On Windows, `python` opens the Microsoft Store?** Python is not installed. See [the tools](tools.md#windows).
- **Your setup does not work in 4 minutes?** Join a neighbour.

## Safe from the start

- Commit before each agent run. Git is the undo.
- Remove approvals only for the capstone folder.
- No secrets and no customer data in a prompt.
- A maximum of 3 agents for each person, until level 7.

## Checkpoints

If a level takes too long, do not stop. Start the next level from a checkpoint. A checkpoint is a branch with a complete solution for each level: `solution/L1` to `solution/L8`. The aim of the workshop is to feel each stage of the factory, not to finish each card yourself.

> **Caution:** commit your work before you change to a checkpoint.

For example, to start level 4 from a complete level 3:

```bash
git fetch origin
git switch -c from-L3 origin/solution/L3
git restore --source origin/main LEVELS.md workbook
```

Each command has a job:

1. `git fetch` gets the newest checkpoints.
2. `git switch -c` makes a new branch from the checkpoint. Your own work stays on your old branch. Get it back with `git switch <your branch>`.
3. `git restore` gets the newest workbook.

Then stop the app and start it again. Git does not track `data/`, so your documents stay. If the app shows no documents, click the "Ingest" button on the home page.

From `solution/L5`, the checkpoints use Claude Code in `config.json`. If you use another agent, do step 6 of [level 5](L5.md#in-the-workshop) again.

The checkpoints show one possible answer for each card. Your answer can be different.

---

[← Previous: The tools](tools.md) · [Contents](../LEVELS.md) · [Next: In the loop, out of the loop →](loop.md)
