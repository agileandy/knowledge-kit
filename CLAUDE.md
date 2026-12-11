# Knowledge Kit — context for agents

Knowledge Kit is a personal knowledge tool with RAG. It is a local web app in Python 3.10+, standard library only. Work is done one backlog card at a time from `BACKLOG.md`.

## Commands

| Task | Command |
|---|---|
| Run all tests | `python -m unittest` |
| Run one card's tests | `python -m unittest tests.test_<slug>` |
| Start the app | `python -m kit` (port from `config.json`; override with `--port N`) |
| Check the harness (L8) | `python -m unittest discover -s harness/checks -p "check_*.py" -t . -k Bronze` |
| Run the harness (L8) | `python -m harness --cards C19,C20,C21` |
| Lint | `ruff check .` (line length 120, target py310) |

Do not install packages. Do not add dependencies to `pyproject.toml`.

## Folders

| Folder | Contents |
|---|---|
| `kit/core/` | Core logic: passages, library, search, store. Answers go here too. |
| `kit/features/` | One module for each feature page. The app finds them automatically. |
| `kit/testing/` | The fake agent (`fake_agent.py`) for tests. |
| `kit/app.py`, `kit/html.py` | HTTP server and HTML helpers. |
| `tests/` | One test file for each card. Fixtures go in `tests/fixtures/`. |
| `library/` | User documents. `library/workshop/` has 20 sample documents. |
| `data/` | App data (`library.json`, `<slug>.json`). Git does not track it. |
| `harness/` | The level 8 harness and its checks. Spec: `workbook/HARNESS_SPEC.md`. |
| `workbook/`, `LEVELS.md` | Workshop handout. Do not edit for a card. |

## Card conventions (from BACKLOG.md)

1. Core logic is in `kit/core/`. Each feature is one module, `kit/features/<slug>.py`. Use `_` in place of `-` in the module name (`import-url` → `import_url.py`).
2. A feature page is at `/<slug>`.
3. A feature keeps its data in `data/<slug>.json`. Only the core changes `data/library.json`.
4. Each card names one test file in its "Tests" line. Use that exact file name. The harness uses it to find complete cards. All tests pass before a card is complete.
5. Tests do not use the network. Tests use saved files in `tests/fixtures/`.
6. Tests do not use a real AI agent. Tests use the fake agent, which gives a fixed reply.
7. Pages escape all text from documents and from the AI before they show it.
8. An error shows a message on the page. An error does not stop the app.
9. A parallel-safe card does not change another feature's module or an existing core module. If it must, the card is not parallel safe.
10. When a user removes a document, a feature keeps its own data for that document, but does not show it. If the user adds the file again, the data comes back.

## How to do a card

1. Read the card in `BACKLOG.md` and the conventions above.
2. Make sure the cards in its "Needs" column are complete.
3. Write the named test file first. Then write the code.
4. Run `python -m unittest`. All tests must pass, not only the new ones.

## Agent command

`agent_command` in `config.json` starts the AI agent in headless mode. `{prompt}` marks the prompt; `{python}` is the Python that runs the app. The agent runs in an empty temporary folder, so set `PYTHONPATH` to the project folder. Tests always use the fake agent, whatever `config.json` says.

## Do not

- Do not use the network or a real AI agent in tests.
- Do not commit `data/`, `.harness/`, `.worktrees/` or `report-*.md`.
- Do not push. The project settings deny `git push`.
