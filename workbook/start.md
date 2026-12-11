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

If you fall behind, start the next level from a checkpoint. A checkpoint is a tag with the state after each level: `after-L1` to `after-L6`, and `after-L8`. Level 7 has no checkpoint.

> **Caution:** commit your work before you change to a checkpoint.

For example, to start level 4 from the state after level 3:

```bash
git switch -c from-L3 after-L3
```

The checkpoints do not have this workbook. Get it back at once:

```bash
git restore --source origin/main LEVELS.md workbook
```

The checkpoints show one possible answer for each card. Your answer can be different.

---

[← Previous: The tools](tools.md) · [Contents](../LEVELS.md) · [Next: In the loop, out of the loop →](loop.md)
