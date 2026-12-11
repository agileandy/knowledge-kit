# Knowledge Kit: advanced backlog

> **Not part of the workshop.** These cards are not part of the code factory build. The workshop, the checkpoints and the harness checks use only the 50 cards in [BACKLOG.md](../BACKLOG.md). Use these cards after the workshop, or if you complete level 8 early and want more.

These 15 cards take the app further: real embeddings, a small local model, an agent that uses tools, and a concept graph in memory that gives more complete answers. Each card builds on cards from the workshop.

## How to use this backlog

- **With one agent:** "Build card C51 from workbook/ADVANCED_BACKLOG.md."
- **With your harness:** give it this file.

  ```bash
  python -m harness --backlog workbook/ADVANCED_BACKLOG.md --cards C51,C55
  ```

- **Needs** lists only cards in this file. The harness waits for them.
- **Builds on** lists the cards in `BACKLOG.md` that must be complete first. The harness does not check this line. Check it yourself before you start a card.
- **A local model server.** Cards C51, C52, C53, C54 and C58 need a model server on your laptop, for example Ollama, llama.cpp or LM Studio. Use a small embedding model and a small chat model. Other cards use the agent command from the workshop, or a local model after C53.

The fields of a card are the same as in [BACKLOG.md](../BACKLOG.md#how-to-read-a-card). "Level: Advanced" means a card from this file.

## Conventions for all cards

The 10 conventions in `BACKLOG.md` apply to these cards too. Read them first. These cards add 5 conventions:

11. The app stays standard library only. A card does not add a package to `pyproject.toml`. A model runs in its own server on the laptop, and the app calls it with `urllib`.
12. Tests do not use a real model. A test starts a fake server on `127.0.0.1` that gives a fixed reply. Convention 5 still applies: tests do not use the internet.
13. Each model call has a time limit. If the server does not answer, the page shows an error message, and the other pages work as before.
14. A card keeps the workshop behaviour as the default, unless the card says otherwise. A new behaviour is an option in `config.json`. The tests of the workshop cards still pass.
15. Each new key in `config.json` has a default in `kit/config.py`, so an old `config.json` still works.

## Summary

| Card | Slug | Size | Parallel safe | Needs | Builds on |
|---|---|---|---|---|---|
| C51 | local-embeddings | L | Yes | - | C39 |
| C52 | vector-index | M | Yes | C51 | C39 |
| C53 | local-model | L | No | - | C05 |
| C54 | tool-agent | L | Yes | C53 | C03, C11, C26 |
| C55 | concept-map | L | Yes | - | C02 |
| C56 | topic-clusters | M | Yes | C55 | C05 |
| C57 | rounded-answer | L | No | C55 | C05, C38 |
| C58 | rerank | M | No | C53 | C05 |
| C59 | query-rewrite | M | No | - | C05 |
| C60 | smart-chunks | M | No | - | C04 |
| C61 | retrieval-eval | M | Yes | - | C03 |
| C62 | answer-check | M | No | - | C05 |
| C63 | traces | M | No | - | C05 |
| C64 | redact | M | No | - | C05 |
| C65 | mcp-server | L | Yes | - | C04, C11 |

## Search by meaning

## C51 local-embeddings
Size: L | Parallel safe: yes | Level: Advanced | Needs: -
Builds on: C39 embeddings.
Outcome: A user finds passages by meaning with a small embedding model on the laptop. No passage leaves the laptop.
Acceptance:
- `config.json` can have `embedding_url` and `embedding_model`, for example an Ollama server at `http://localhost:11434`.
- `kit/core/embed.py` sends the passages in batches of 32 with `urllib`. The app adds no new package.
- The app keeps the vectors in `data/vectors.bin` (32-bit floats, with the `array` module) and their passage ids in `data/vectors.json`.
- The app embeds only new or changed passages. If the model name changes, the app embeds all passages again.
- If the server does not answer, the page tells the user how to start one. Keyword search works as before.
- Tests: tests/test_local_embeddings.py passes. The tests use a fake embedding server on the loopback address.

## C52 vector-index
Size: M | Parallel safe: yes | Level: Advanced | Needs: C51
Builds on: C39 embeddings.
Outcome: Search by meaning stays fast when the library has 100,000 passages.
Acceptance:
- At startup, `kit/core/vector_index.py` builds an index in memory from `data/vectors.bin`.
- The index uses random projection. 12 random planes give each vector a 12-bit bucket key. A query checks its own bucket and each bucket that differs by one bit. `index_planes` in `config.json` changes the number of planes.
- If the index finds fewer than 10 candidates, the search checks all vectors.
- The "Vector index" page shows the number of vectors, the build time, and the recall at 10 against a full search. It uses 20 random passages as the queries.
- Tests: tests/test_vector_index.py passes. A test with 2,000 vectors in 20 clusters and a fixed seed checks that the recall at 10 is 0.8 or more.

## A local model

## C53 local-model
Size: L | Parallel safe: no | Level: Advanced | Needs: -
Builds on: C05 ask.
Outcome: The app uses a small model on the laptop for each AI step. No passage leaves the laptop.
Acceptance:
- `agent_backend` in `config.json` is "command" (the default, as in C05) or "http".
- With "http", `kit/core/agent.py` sends the prompt to `model_url` with `model_name`, in the OpenAI-compatible chat format (`/v1/chat/completions`). Ollama, llama.cpp and LM Studio give this format.
- The time limit and the error messages are the same as for the agent command.
- The "Model" page shows the backend and the model name. A "Test" button sends "Reply with OK", and the page shows the reply and the time.
- Each feature that uses the agent works with both backends, with no change to the feature.
- Tests: tests/test_local_model.py passes. The tests use a fake chat server on the loopback address. The C05 tests also pass.

## C54 tool-agent
Size: L | Parallel safe: yes | Level: Advanced | Needs: C53
Builds on: C03 search, C11 passage, C26 concepts.
Outcome: A user asks a hard question, and a small agent looks through the library by itself before it answers.
Acceptance:
- The "Research" page has a question field.
- The model gets 3 tools: `search(query)` from C03, `passage(id)` from C11 and `concept(name)` from C26. The prompt describes each tool and its JSON form.
- In each step, the model replies with one JSON object: a tool call, or the final answer with citations.
- The app runs the tool and sends the result to the model. The maximum is 6 steps. After 6 steps, the app asks for the final answer.
- A reply that is not valid JSON counts as one step. The app tells the model what was wrong.
- The page shows the answer and the trace: each step, each tool call and the size of each result.
- Tests: tests/test_tool_agent.py passes. The fake server gives a fixed sequence of tool calls, then an answer.

## A concept graph in memory

## C55 concept-map
Size: L | Parallel safe: yes | Level: Advanced | Needs: -
Builds on: C02 ingest.
Outcome: A user sees the topics that are related to a word or phrase at once, with no AI call.
Acceptance:
- At startup, `kit/core/concept_map.py` builds a graph in memory from all passages. It does not write a data file.
- The nodes are the words and the two-word phrases that are in 3 or more passages. Common words are not nodes.
- Two nodes have an edge if they are in the same passage. The edge weight is the pointwise mutual information (PMI) of the two nodes. The graph keeps the 10 strongest edges of each node.
- When a document is added or removed, the app changes the graph for that document only.
- The "Topics" page has a field. It shows the 10 nearest topics, each with its weight and 2 example passages. Each topic is a link to its own Topics page.
- Tests: tests/test_concept_map.py passes. A test with 6 fixture documents checks the edges, and checks the graph after a document is removed.

## C56 topic-clusters
Size: M | Parallel safe: yes | Level: Advanced | Needs: C55
Builds on: C05 ask.
Outcome: A user sees the main themes of the whole library, as groups of topics.
Acceptance:
- `kit/core/clusters.py` makes groups from the C55 graph with label propagation. It uses a fixed seed, so the same library gives the same groups.
- The "Themes" page lists each group with its 5 top topics, its number of passages and its documents.
- "Summarise" asks the agent for a summary of 2 sentences for a group, from its 8 most central passages.
- The app keeps each summary in `data/topic-clusters.json`, with the top topics of its group. If the top topics of a group change, the group gets a new summary.
- Tests: tests/test_topic_clusters.py passes. Fixtures with 2 clear themes give 2 groups. The tests use the fake agent.

## C57 rounded-answer
Size: L | Parallel safe: no | Level: Advanced | Needs: C55
Builds on: C05 ask, C38 graph-ask.
Outcome: An answer looks at the question from more than one side, and tells the user what else the library has on the subject.
Acceptance:
- Ask has a "Rounded answer" option.
- With the option on, the app finds the 3 strongest C55 topics next to the topics of the question. For each topic, it finds 2 passages, in addition to the 5 passages of C05. A passage is not used two times.
- The prompt groups the passages by topic. It tells the AI to answer the question first, then to add one sentence for each related topic that the passages support.
- Under the answer, the page shows "Related topics", with links to the Topics page.
- With the option off, Ask works as in C05.
- Tests: tests/test_rounded_answer.py passes, with a test that checks the topic groups in the prompt. The C05 tests also pass.

## Better answers

## C58 rerank
Size: M | Parallel safe: no | Level: Advanced | Needs: C53
Builds on: C05 ask.
Outcome: Ask uses the passages that answer the question best, not only the passages with the most matching words.
Acceptance:
- `rerank` in `config.json` turns this on. The default is off.
- With `rerank` on, Ask gets the 20 best passages from search. In one prompt, the model gives each passage a score from 0 to 10 for the question, as JSON: `[{"id": "...", "score": 7}]`.
- Ask uses the 5 passages with the highest scores.
- If the reply is not valid JSON, Ask uses the search order and shows a notice.
- Tests: tests/test_rerank.py passes. The fake server gives scores that change the order. The C05 tests also pass.

## C59 query-rewrite
Size: M | Parallel safe: no | Level: Advanced | Needs: -
Builds on: C05 ask.
Outcome: Ask finds the right passages, also when the words of the user are different from the words in the notes.
Acceptance:
- `query_rewrite` in `config.json` turns this on. The default is off.
- With `query_rewrite` on, the agent writes 3 other forms of the question, as a JSON list.
- The app searches with the question and with each form. It merges the results with reciprocal rank fusion, with k = 60.
- The answer page shows the forms that the app used.
- If the reply is not valid JSON, the app searches with the question only.
- Tests: tests/test_query_rewrite.py passes. A test checks the fusion order with fixed result lists.

## C60 smart-chunks
Size: M | Parallel safe: no | Level: Advanced | Needs: -
Builds on: C04 citations.
Outcome: Each passage holds one complete idea, so search and answers get clearer passages.
Acceptance:
- `chunking` in `config.json` is "words" (the default, as in C01) or "structure".
- With "structure", the app splits a document at Markdown headings and blank lines. It joins short paragraphs into passages of up to 120 words. It splits a long paragraph at the ends of sentences, so no passage has more than 200 words.
- Each passage keeps the path of the headings above it, for example "Setup > Install". The citations from C04 show this path.
- When the setting changes, the "Ingest" page tells the user to ingest the library again.
- Tests: tests/test_smart_chunks.py passes. The C01 tests also pass with the default setting.

## Measure and control

## C61 retrieval-eval
Size: M | Parallel safe: yes | Level: Advanced | Needs: -
Builds on: C03 search. Use it to compare C39, C40, C51, C58, C59 and C60.
Outcome: A user measures which search setting finds the right passages, before they change a setting.
Acceptance:
- `eval/questions.json` has questions. Each question has the ids of the passages that answer it, with the default chunking. The card adds 20 questions for the sample library.
- `python -m kit.eval` runs each search mode that the app has (keyword, embeddings, hybrid). For each mode, it prints the recall at 5 and the mean reciprocal rank (MRR).
- The "Evaluation" page shows the last results and their date, from `data/retrieval-eval.json`.
- If a mode is below `eval_min_recall` in `config.json`, the command stops with exit code 1. A harness can use it as a check.
- Tests: tests/test_retrieval_eval.py passes. A test checks the recall and the MRR with fixed result lists.

## C62 answer-check
Size: M | Parallel safe: no | Level: Advanced | Needs: -
Builds on: C05 ask.
Outcome: A user sees which parts of an answer the library does not support. The agent proposes, and a second check decides.
Acceptance:
- `answer_check` in `config.json` turns this on. The default is off.
- With `answer_check` on, the app splits each answer into sentences. In one prompt, it asks the agent whether each cited passage supports its sentence. The reply is a JSON list of "yes", "partly" or "no".
- The page marks each "no" sentence in red and each "partly" sentence in amber. It marks a sentence with no citation as "no citation".
- If the reply is not valid JSON, the page shows the answer with a notice that the check failed.
- Tests: tests/test_answer_check.py passes. The fake agent gives a fixed list.

## C63 traces
Size: M | Parallel safe: no | Level: Advanced | Needs: -
Builds on: C05 ask.
Outcome: A user sees what happened for each question: what the search found, what the AI got, and the time of each step.
Acceptance:
- For each question, Ask writes one JSON line to `data/traces.jsonl`. The line has the time, the question, the passage ids and scores, the prompt size in characters, the backend, the time of each step and the result.
- The file keeps the last 500 questions.
- The "Traces" page lists the questions. A click on a question shows its full trace, with the prompt.
- Tests: tests/test_traces.py passes, with a test for the limit of 500.

## C64 redact
Size: M | Parallel safe: no | Level: Advanced | Needs: -
Builds on: C05 ask.
Outcome: Private details in the notes do not go to the AI provider.
Acceptance:
- `redact` in `config.json` turns this on. The default is off.
- With `redact` on, `kit/core/redact.py` changes the prompt before the app sends it. It replaces email addresses, phone numbers, card numbers and strings that look like API keys with labels, for example `[EMAIL 1]`.
- In one prompt, the same value always gets the same label. The app puts the real values back in the answer before the page shows it.
- If C63 is complete, the trace keeps only the changed prompt.
- Tests: tests/test_redact.py passes, with a test for each kind of value, and a test that the answer gets the real values back.

## Use the library from other tools

## C65 mcp-server
Size: L | Parallel safe: yes | Level: Advanced | Needs: -
Builds on: C04 citations, C11 passage.
Outcome: The coding agent of a user, for example Claude Code, searches their notes while it works.
Acceptance:
- `python -m kit.mcp` runs an MCP server on standard input and output, with JSON-RPC 2.0. It uses only the standard library.
- The server answers `initialize`, `tools/list` and `tools/call`.
- It has 3 tools: `search_notes(query, limit)`, `read_passage(id)` and `list_documents()`. Each result has its citation from C04.
- The server only reads the library. No tool changes a file.
- The "MCP" page shows the command that adds the server to Claude Code: `claude mcp add knowledge-kit -- python -m kit.mcp`.
- Tests: tests/test_mcp.py passes. The tests start the server in a subprocess and send JSON-RPC messages to it.
