# Knowledge Kit backlog

Knowledge Kit is a personal knowledge tool with RAG. It is a local web app in Python, standard library only. This backlog has 50 cards. Nobody completes it by hand in the workshop. This is intentional.

## How to read a card

| Field | Meaning |
|---|---|
| Size | S: one function or one simple page. M: a page with logic and stored data. L: several parts, or an AI step that the app must parse. |
| Parallel safe | Yes: the card changes only its own module, its own tests and its own data file. You can give it to an agent at the same time as other parallel-safe cards. No: the card changes code that other cards use. Do it alone. |
| Level | The workshop level that uses the card. "After" means a card for after the workshop. |
| Needs | The cards that must be complete before this card starts. A harness must not start a card before its needs are complete. |

## Conventions for all cards

1. The core logic is in `kit/core/`. Each feature is one module in `kit/features/<slug>.py`. In the module name, use `_` in place of `-`, for example `import_url.py` for `import-url`. The app finds each feature module automatically and adds it to the menu.
2. A feature page is at `/<slug>`.
3. A feature keeps its data in its own file, `data/<slug>.json`. The library is in `data/library.json`. Only the core changes the library file.
4. Each card names one test file in its "Tests" line. All tests pass before a card is complete. The harness finds the complete cards from these files, so give the test file the name that the card gives.
5. Tests do not use the network. Tests use saved files in `tests/fixtures/`. Make the folder if it does not exist.
6. Tests do not use a real AI agent. Tests use the fake agent, which gives a fixed reply.
7. Pages escape all text from documents and from the AI before they show it.
8. An error shows a message on the page. An error does not stop the app.
9. A parallel-safe card does not change another feature's module or a core module that exists. If a card needs a change there, the card is not parallel safe.
10. When a user removes a document, each feature keeps its own data for that document. A feature does not show data for a document that is not in the library. If the user adds the same file again, the data comes back.

## Summary

| Card | Slug | Size | Parallel safe | Level | Needs |
|---|---|---|---|---|---|
| C01 | passages | S | Yes | L1 | - |
| C02 | ingest | S | Yes | L2 | C01 |
| C03 | search | M | Yes | L3 | C02 |
| C04 | citations | M | No | L4 | C03 |
| C05 | ask | L | No | L5 | C04 |
| C06 | import-url | M | Yes | L6 | C02 |
| C07 | notebook | M | Yes | L6 | C05 |
| C08 | library | M | Yes | L6 | C02 |
| C09 | tags | M | Yes | L7 | C02 |
| C10 | stats | S | Yes | L7 | C02 |
| C11 | passage | S | Yes | L7 | C04 |
| C12 | outline | S | Yes | L7 | C02 |
| C13 | new-note | S | Yes | L7 | C02 |
| C14 | today | S | Yes | L7 | C02 |
| C15 | terms | S | Yes | L7 | C02 |
| C16 | reading-list | S | Yes | L7 | C02 |
| C17 | annotations | M | Yes | L7 | C02 |
| C18 | saved-searches | S | Yes | L7 | C03 |
| C19 | summary | M | Yes | L8 | C05 |
| C20 | related | M | Yes | L8 | C03 |
| C21 | duplicates | M | Yes | L8 | C04 |
| C22 | export | S | Yes | L8 | C02 |
| C23 | backup | M | Yes | L8 | C02 |
| C24 | quiz | M | Yes | L8 | C05 |
| C25 | health | M | Yes | L8 | C02 |
| C26 | concepts | L | Yes | L8 (gold) | C05 |
| C27 | highlight | S | No | After | C03 |
| C28 | citation-links | S | No | After | C05, C11 |
| C29 | no-answer | M | No | After | C05 |
| C30 | follow-up | L | No | After | C05 |
| C31 | search-filters | M | No | After | C03, C09 |
| C32 | changed-files | M | No | After | C04 |
| C33 | links | L | Yes | After | C26 |
| C34 | concept | M | Yes | After | C11, C33 |
| C35 | graph | L | Yes | After | C33 |
| C36 | spread | M | Yes | After | C26 |
| C37 | graph-search | L | No | After | C03, C33 |
| C38 | graph-ask | L | No | After | C05, C37 |
| C39 | embeddings | L | Yes | After | C02 |
| C40 | hybrid | M | No | After | C03, C39 |
| C41 | recent | S | Yes | L7 (orchestrator) | C02 |
| C42 | reading-time | S | Yes | L7 (orchestrator) | C02 |
| C43 | phrase | S | Yes | L7 (orchestrator) | C02 |
| C44 | urls | S | Yes | L7 (orchestrator) | C02 |
| C45 | todos | S | Yes | L7 (orchestrator) | C02 |
| C46 | questions | S | Yes | L7 (orchestrator) | C02 |
| C47 | timeline | S | Yes | L7 (orchestrator) | C02 |
| C48 | quotes | S | Yes | L7 (orchestrator) | C02 |
| C49 | acronyms | S | Yes | L7 (orchestrator) | C02 |
| C50 | code-blocks | S | Yes | L7 (orchestrator) | C02 |

## Session core (L1 to L5)

## C01 passages
Size: S | Parallel safe: yes | Level: L1 | Needs: -
Outcome: The app splits a document into passages that are small enough to search and to send to the AI.
Acceptance:
- `split_passages(text, size=80, overlap=20)` in `kit/core/passages.py` returns a list of strings.
- Each passage has a maximum of `size` words.
- Each passage after the first starts with the last `overlap` words of the passage before it.
- Empty text, or text with only spaces, gives an empty list.
- If `overlap` is equal to or more than `size`, the function raises `ValueError`.
- Tests: tests/test_passages.py passes.

## C02 ingest
Size: S | Parallel safe: yes | Level: L2 | Needs: C01
Outcome: A user puts a folder of notes into the library. The home page shows how many documents the library has.
Acceptance:
- `kit/core/library.py` reads each `.md` and `.txt` file in the `library/` folder and its subfolders.
- Each document has an id, a title, the file path and its passages from C01.
- The title is the first markdown heading. If the file has no heading, the title is the file name.
- The library has the functions `add`, `get`, `list_all` and `remove`. It saves to `data/library.json`.
- If a user ingests the same folder 2 times, the library has no duplicate documents.
- The home page shows "N documents" and an "Ingest" button.
- Tests: tests/test_library.py passes. The tests use a temporary folder.

## C03 search
Size: M | Parallel safe: yes | Level: L3 | Needs: C02
Outcome: A user types a query and sees the passages that match it best, in order.
Acceptance:
- `kit/core/search.py` gives each passage a keyword score (TF-IDF or BM25).
- Upper case and lower case letters give the same score.
- Common words (for example "the", "and", "is") do not add to the score.
- The search gives a maximum of 10 passages, highest score first. A passage with a score of 0 is not in the results.
- The "Search" page has a query field. Each result shows the document title, the score and the passage text.
- An empty query shows "Type a query". A query with no matches shows "No results".
- Tests: tests/test_search.py passes.

## C04 citations
Size: M | Parallel safe: no | Level: L4 | Needs: C03
Outcome: Each search result shows where its passage came from, so that the user can check it.
Acceptance:
- Each passage keeps its document id, its section heading and its start line number.
- The section heading is the nearest markdown heading above the passage. If there is no heading, the section is empty.
- Each search result shows "Title > Section, line N".
- If `data/library.json` has no citation fields, the app ingests the library again when it starts.
- Tests: tests/test_search.py passes, with new tests for the citation fields. The tests for C01 and C02 also pass.
- Caution: This card changes the code of C01, C02 and C03.

## C05 ask
Size: L | Parallel safe: no | Level: L5 | Needs: C04
Outcome: A user asks a question in plain language and gets an answer that cites passages from the library.
Acceptance:
- The "Ask" page has a question field.
- `kit/core/ask.py` finds the 5 best passages with C03.
- The prompt has the question and the passages, numbered [1] to [5]. It tells the AI to use only these passages and to cite them by number.
- `kit/core/agent.py` runs the agent command from `config.json` with the prompt. The time limit is 120 seconds.
- The app runs the agent in an empty temporary folder, so that the agent does not work on the project files.
- In the temporary folder, the agent command still finds the `kit` package. For example, the app sets `PYTHONPATH` to the project folder. The fake agent (`python -m kit.testing.fake_agent`) needs this.
- The page shows the answer. Under the answer, it shows each cited passage with its citation from C04.
- If the agent fails, or the time limit ends, the page shows an error message.
- If the search finds no passages, the page shows "Nothing in your library matches this question". The app does not run the agent.
- Tests: tests/test_ask.py passes. The tests use the fake agent. One test makes sure that the prompt has the question and all 5 passages.

## Parallel cards (L6)

## C06 import-url
Size: M | Parallel safe: yes | Level: L6 | Needs: C02
Outcome: A user adds a web page to the library from its address.
Acceptance:
- The "Import" page has an address field and an "Add" button.
- The app removes the HTML tags, keeps the page title, and makes passages.
- A page that does not load shows an error message. The library does not change.
- Tests: tests/test_import_url.py passes. The tests use a saved HTML file, not the network.

## C07 notebook
Size: M | Parallel safe: yes | Level: L6 | Needs: C05
Outcome: A user keeps a notebook of useful answers to read again later.
Acceptance:
- The "Notebook" page has a question field. It gets the answer with the C05 function.
- The page saves the question, the answer, the citations and the date to `data/notebook.json`.
- The page lists the saved entries, newest first. A user can delete an entry.
- "Export" downloads the notebook as one markdown file, with the citations under each answer.
- Tests: tests/test_notebook.py passes. The tests use the fake agent.

## C08 library
Size: M | Parallel safe: yes | Level: L6 | Needs: C02
Outcome: A user sees all the documents in the library, opens one, and removes the documents that they do not want.
Acceptance:
- The "Library" page lists each document with its title, its path and its passage count, sorted by title.
- A click on a title opens the document page, with the full text.
- "Remove" removes the document from the library after the user confirms. The file on the disk does not change.
- Tests: tests/test_library_page.py passes.

## Demo cards (L7)

## C09 tags
Size: M | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user groups documents with tags.
Acceptance:
- The "Tags" page lets a user add a tag to a document and remove a tag from it.
- The app changes each tag to lower case, and changes spaces to hyphens.
- The page lists each tag with its document count. A click on a tag lists its documents.
- Tags are in `data/tags.json`. The page does not show the tags of a removed document (convention 10).
- Tests: tests/test_tags.py passes.

## C10 stats
Size: S | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user sees how large the library is and what it is about.
Acceptance:
- The "Stats" page shows the number of documents, passages and words, and the average words in a passage.
- Count the words in the document text, not in the passages, because neighbouring passages share words. A word is a run of letters or digits.
- It shows the 10 largest documents, by word count.
- It shows the 20 most frequent words. Common words are not in this list.
- An empty library shows "The library is empty".
- Tests: tests/test_stats.py passes.

## C11 passage
Size: S | Parallel safe: yes | Level: L7 | Needs: C04
Outcome: A user opens one passage and reads it in its context.
Acceptance:
- `/passage?id=<id>` shows the passage, its citation, and the passage before it and after it in the same document.
- The page has a link to the full document.
- The page is not in the menu, because it needs a passage id. In this card, other pages do not link to it.
- An unknown id shows "Passage not found", with HTTP status 404.
- Tests: tests/test_passage.py passes.

## C12 outline
Size: S | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user sees the structure of a document before they read it.
Acceptance:
- The "Outline" page shows the markdown headings of a document as a tree. Each level has more indent than the level above it.
- A document with no headings shows "No headings".
- Tests: tests/test_outline.py passes.

## C13 new-note
Size: S | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user writes a short note in the app, and the note goes into the library.
Acceptance:
- The "New note" page has a title field and a text field.
- The app saves the note as `library/notes/<title-slug>.md`, then ingests it.
- If the file name exists, the app adds a number to the name. It does not write over a file.
- An empty title or empty text shows an error message.
- Tests: tests/test_new_note.py passes. The tests use a temporary folder.

## C14 today
Size: S | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user sees one passage from their library each day, to find ideas again.
Acceptance:
- The "Today" page shows one passage and its document title.
- The app selects the passage from the date. The passage is the same for all of one day, and different on the next day.
- Use the date as the seed of a random choice, so that two days in a row do not show neighbouring passages.
- An empty library shows "The library is empty".
- Tests: tests/test_today.py passes. The tests set the date.

## C15 terms
Size: S | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user sees the main words in the library and searches for one with a click.
Acceptance:
- The "Terms" page shows the 50 most frequent words. Common words and words of digits only, for example years, are not in this list.
- The font size shows the frequency, in 5 sizes.
- Each word links to `/search?q=<word>`.
- Tests: tests/test_terms.py passes.

## C16 reading-list
Size: S | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user tracks which documents they have read.
Acceptance:
- Each document has a status: "to read", "reading" or "done". The default is "to read".
- The "Reading list" page groups the documents by status. A user can change a status.
- Statuses are in `data/reading-list.json`.
- Tests: tests/test_reading_list.py passes.

## C17 annotations
Size: M | Parallel safe: yes | Level: L7 | Needs: C02
Outcome: A user writes personal notes about a document, apart from its text.
Acceptance:
- The "Annotations" page for a document lists its annotations with their dates, newest first.
- A user can add, edit and delete an annotation.
- Annotations are in `data/annotations.json`. Search does not include annotations.
- Tests: tests/test_annotations.py passes.

## C18 saved-searches
Size: S | Parallel safe: yes | Level: L7 | Needs: C03
Outcome: A user keeps the queries that they use frequently.
Acceptance:
- The "Saved searches" page saves a query with a name. If the name exists, the new query replaces the old query, and the page tells the user.
- Each saved search links to `/search?q=<query>`. A user can delete a saved search.
- Saved searches are in `data/saved-searches.json`.
- Tests: tests/test_saved_searches.py passes.

## Harness cards (L8)

## C19 summary
Size: M | Parallel safe: yes | Level: L8 | Needs: C05
Outcome: A user reads a short summary of a long document.
Acceptance:
- The "Summary" page for a document gets a summary of 150 words or less from the agent.
- If the document has more than 20 passages, the prompt uses the first 20.
- The app keeps each summary in `data/summary.json`. "Refresh" gets a new summary.
- If the agent fails, the page shows an error message and keeps the old summary.
- Tests: tests/test_summary.py passes. The tests use the fake agent.

## C20 related
Size: M | Parallel safe: yes | Level: L8 | Needs: C03
Outcome: A user finds the documents that are about the same subject as the document that they read.
Acceptance:
- The "Related" page for a document shows the 5 most similar documents, with a score.
- The score is the cosine similarity of the word counts. Common words are not in the counts.
- The document itself is not in the list.
- Tests: tests/test_related.py passes.

## C21 duplicates
Size: M | Parallel safe: yes | Level: L8 | Needs: C04
Outcome: A user finds text that is in the library more than one time.
Acceptance:
- The "Duplicates" page lists pairs of passages from different documents that are almost the same.
- Two passages are almost the same if the Jaccard similarity of their 5-word sequences is 0.6 or more.
- Each pair shows both citations from C04.
- Tests: tests/test_duplicates.py passes.

## C22 export
Size: S | Parallel safe: yes | Level: L8 | Needs: C02
Outcome: A user takes a full copy of the library to another computer.
Acceptance:
- "Export" downloads a zip file. The zip file has each document as a markdown file, and `library.json`.
- Tests: tests/test_export.py passes. The test opens the zip file and checks its contents.

## C23 backup
Size: M | Parallel safe: yes | Level: L8 | Needs: C02
Outcome: A user makes a backup of all app data and restores it when necessary.
Acceptance:
- "Backup now" writes the `data/` folder to `backups/kit-YYYYMMDD-HHMMSS.zip`.
- The "Backup" page lists the backups, newest first.
- "Restore" replaces the `data/` folder after the user confirms. Before it restores, the app makes a backup of the current data.
- Tests: tests/test_backup.py passes. The tests use a temporary folder.

## C24 quiz
Size: M | Parallel safe: yes | Level: L8 | Needs: C05
Outcome: A user tests what they remember from a document.
Acceptance:
- The "Quiz" page for a document gets 3 questions and their answers from the agent, as JSON.
- The page shows each question. Each answer is hidden until the user opens it.
- If the reply is not valid JSON, the page shows an error message.
- Tests: tests/test_quiz.py passes. The tests use the fake agent, with one valid reply and one reply that is not valid.

## C25 health
Size: M | Parallel safe: yes | Level: L8 | Needs: C02
Outcome: A user finds the problems in the library before the problems give bad answers.
Acceptance:
- The "Health" page lists, with a count for each:
  - files in `library/` that are not in the library,
  - documents whose file is missing,
  - documents whose file changed after the last ingest,
  - documents with no passages.
- Tests: tests/test_health.py passes. The tests use a temporary folder.

## C26 concepts
Size: L | Parallel safe: yes | Level: L8 (gold) | Needs: C05
Outcome: A user sees the main concepts in each document. This is the first step to a concept graph.
Acceptance:
- For each document, the agent gives 3 to 10 concepts as JSON: `[{"name": "...", "description": "..."}]`.
- The app changes each name to lower case and removes the spaces at the start and the end. Concepts with the same name are one concept.
- For each concept, the app keeps the ids of the passages that contain its name. The data is in `data/concepts.json`.
- The "Concepts" page lists each concept with its document count. It has a button for one document and a button for all documents.
- If the reply for a document is not valid JSON, the app records an error for that document and continues with the next document.
- Tests: tests/test_concepts.py passes. The tests use the fake agent.

## Improvements (after the workshop)

## C27 highlight
Size: S | Parallel safe: no | Level: After | Needs: C03
Outcome: A user sees quickly why each search result matches the query.
Acceptance:
- In the search results, each query word is marked.
- The app escapes the passage text before it marks the words.
- Tests: tests/test_highlight.py passes. It has a test with HTML in a passage. The C03 tests also pass.
- Caution: This card changes the C03 page.

## C28 citation-links
Size: S | Parallel safe: no | Level: After | Needs: C05, C11
Outcome: A user opens the source of a citation with one click.
Acceptance:
- Each citation in the search results links to its C11 passage page.
- Each [n] in an answer links to the passage page of passage n.
- A number that is not a passage stays as text.
- Tests: tests/test_citation_links.py passes. The C03 and C05 tests also pass.

## C29 no-answer
Size: M | Parallel safe: no | Level: After | Needs: C05
Outcome: The app tells the user when the library does not answer the question, and does not invent an answer.
Acceptance:
- If the best passage score is less than `min_score` in `config.json`, the page shows "Your library does not have a good answer". It shows the 3 nearest passages and does not run the agent.
- The prompt tells the AI to reply "NOT IN LIBRARY" if the passages do not answer the question. The page shows this reply as a clear message.
- Tests: tests/test_no_answer.py passes, with a test for each case. The C05 tests also pass.

## C30 follow-up
Size: L | Parallel safe: no | Level: After | Needs: C05
Outcome: A user asks a follow-up question, and the app keeps the context of the conversation.
Acceptance:
- The search and the prompt for a follow-up question include the last 3 questions and answers of the conversation.
- "New conversation" removes the conversation context.
- Conversations are in `data/conversations.json`. A browser cookie holds the conversation id.
- Tests: tests/test_follow_up.py passes, with a test for a conversation of 3 questions. The C05 tests also pass.

## C31 search-filters
Size: M | Parallel safe: no | Level: After | Needs: C03, C09
Outcome: A user searches only one part of the library.
Acceptance:
- The search page has a tag filter and a folder filter.
- If both filters have a value, a result must match both.
- Tests: tests/test_search_filters.py passes, with a test for each filter. The C03 tests also pass.

## C32 changed-files
Size: M | Parallel safe: no | Level: After | Needs: C04
Outcome: Ingest is fast for a large library, because it reads only the files that changed.
Acceptance:
- The app keeps a SHA-256 hash of each file. It ingests only new files and files with a new hash.
- The app removes the documents whose files are missing.
- After ingest, the page shows "N new, N changed, N removed, N unchanged".
- Tests: tests/test_changed_files.py passes, with a test for each of the 4 cases. The C02 tests also pass.

## Graph (after the workshop)

## C33 links
Size: L | Parallel safe: yes | Level: After | Needs: C26
Outcome: The app knows how the concepts in the library relate to each other, and where the evidence is.
Acceptance:
- For each document, the agent gives the links between its concepts as JSON: `[{"from": "...", "type": "...", "to": "...", "passage": "<id>"}]`.
- The link types are: uses, part-of, causes, contrasts-with, example-of, related-to. The app changes an unknown type to related-to.
- The app ignores a link to a concept that is not in C26.
- Each link keeps the id of its evidence passage. Links are in `data/links.json`.
- Tests: tests/test_links.py passes. The tests use the fake agent.

## C34 concept
Size: M | Parallel safe: yes | Level: After | Needs: C11, C33
Outcome: A user reads everything that the library says about one concept on one page.
Acceptance:
- `/concept?name=<name>` shows the description, the documents, and the links in and out, grouped by type.
- Each link has a link to its evidence passage (C11).
- An unknown name shows "Concept not found", with HTTP status 404.
- Tests: tests/test_concept.py passes.

## C35 graph
Size: L | Parallel safe: yes | Level: After | Needs: C33
Outcome: A user sees the concept graph as a picture and moves through it.
Acceptance:
- The "Graph" page draws the concepts and links as SVG, made on the server. It uses no JavaScript library.
- The node size shows the document count. Each link shows its type.
- A user selects one concept and a depth of 1 or 2. The page shows that concept and its neighbours to that depth.
- The page shows a maximum of 50 nodes.
- A click on a node opens its concept page.
- Tests: tests/test_graph.py passes. The tests check the SVG nodes and links.

## C36 spread
Size: M | Parallel safe: yes | Level: After | Needs: C26
Outcome: A user sees which ideas many documents discuss, and which ideas come mainly from one document.
Acceptance:
- For each concept, the "Spread" page shows the number of documents that discuss it.
- It also shows the percentage of mentions that come from the top document.
- A concept is "widely discussed" if 3 or more documents discuss it and the top document has less than 50% of the mentions. Other concepts are "concentrated".
- A user can sort by each column.
- Tests: tests/test_spread.py passes.

## C37 graph-search
Size: L | Parallel safe: no | Level: After | Needs: C03, C33
Outcome: A search also finds passages about concepts that are related to the query.
Acceptance:
- The search page has a "Use the graph" option.
- With the option on, the search adds the concepts that link to the query concepts (depth 1) to the query, with half weight.
- Each result that the graph added shows the concept that added it.
- Tests: tests/test_graph_search.py passes. The C03 tests also pass.

## C38 graph-ask
Size: L | Parallel safe: no | Level: After | Needs: C05, C37
Outcome: An answer uses the relations between concepts, not only the text of the passages.
Acceptance:
- Ask uses the C37 search.
- The prompt includes the links between the concepts that the search found, each with its evidence passage number.
- An answer can cite a link. The page shows the link and its evidence passage.
- Tests: tests/test_graph_ask.py passes, with a test that checks the links in the prompt. The C05 tests also pass.

## Optional (after the workshop)

## C39 embeddings
Size: L | Parallel safe: yes | Level: After | Needs: C02
Outcome: A user who has a local model or an API key finds passages by meaning, not only by keywords.
Acceptance:
- `config.json` can have an embedding command. The command reads text on standard input and writes a JSON list of numbers.
- The "Embeddings" page makes a vector for each passage and keeps the vectors in `data/embeddings.json`.
- The page has a query field. It shows the 10 passages with the highest cosine similarity.
- If there is no embedding command, the page tells the user how to configure one. The other pages work as before.
- Tests: tests/test_embeddings.py passes. The tests use a fake embedding command.

## C40 hybrid
Size: M | Parallel safe: no | Level: After | Needs: C03, C39
Outcome: Search uses keywords and meaning together, for better results.
Acceptance:
- The search page has a "Hybrid" option.
- The score is `w x keyword score + (1 - w) x embedding score`. Both scores are scaled from 0 to 1. `w` is in `config.json`, and the default is 0.5.
- If a passage has no vector, the search uses the keyword score only and shows a notice.
- Tests: tests/test_hybrid.py passes. The C03 tests also pass.

## Orchestrator cards (L7)

At level 7, an orchestrator agent starts one worker for each of these cards. Each card only reads the library and adds one page, so all 10 can run at the same time.

## C41 recent
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees the documents that changed most recently.
Acceptance:
- The "Recent" page lists the 10 documents with the newest file modification time, newest first.
- Each row shows the title, the path and the date and time of the change.
- If the file of a document is not on the disk, the row shows "File not found" in place of the date. The page does not stop.
- An empty library shows "The library is empty".
- Tests: tests/test_recent.py passes. The tests set the file times.

## C42 reading-time
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees how long each document takes to read.
Acceptance:
- The "Reading time" page lists each document with its word count and its reading time, longest first.
- The reading time is the word count divided by 200, rounded up to whole minutes. The minimum is 1 minute.
- Count the words in the document text, not in the passages. A word is a run of letters or digits.
- The page shows the total reading time of the library in hours and minutes.
- An empty library shows "The library is empty".
- Tests: tests/test_reading_time.py passes.

## C43 phrase
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user finds each place where an exact phrase occurs.
Acceptance:
- The "Phrase" page has a text field. It lists each passage that contains the exact phrase, with its document title.
- The match ignores upper and lower case and extra spaces. It does not match a part of a word: "art" does not match "start".
- The page shows the number of matches. It shows the phrase in bold in each passage.
- An empty phrase shows an error message. No match shows "No passages contain this phrase".
- Tests: tests/test_phrase.py passes.

## C44 urls
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees all the web links in the library.
Acceptance:
- The "Links" page lists each `http://` or `https://` address in the documents, grouped by document title.
- A markdown link `[text](address)` shows its text and its address. A bare address shows the address only.
- An address that occurs more than one time in a document shows one time, with its count.
- The page does not open the addresses. Tests do not use the network.
- A library with no addresses shows "No links".
- Tests: tests/test_urls.py passes.

## C45 todos
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees all the open tasks in their notes on one page.
Acceptance:
- The "Todos" page lists each line that starts with `- [ ]`, or that contains `TODO:`, grouped by document title.
- A line that starts with `- [x]` is a done task. The page does not show it.
- Each document group shows its open task count. A document with no open tasks is not on the page.
- An empty library, or a library with no open tasks, shows "No open tasks".
- Tests: tests/test_todos.py passes.

## C46 questions
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees the questions that their notes ask.
Acceptance:
- The "Questions" page lists each sentence that ends with "?", grouped by document title.
- A sentence starts after ".", "!", "?" or a line break. A line in a code block is not a sentence.
- The same question in one document shows one time.
- A library with no questions shows "No questions".
- Tests: tests/test_questions.py passes.

## C47 timeline
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees the dates in the library in time order.
Acceptance:
- The "Timeline" page finds dates in the form `YYYY-MM-DD` in the documents.
- It lists them oldest first. Each row shows the date, the document title and the line that contains the date.
- A text that has the form of a date but is not a real date, for example `2026-13-40`, is not on the page.
- A library with no dates shows "No dates".
- Tests: tests/test_timeline.py passes.

## C48 quotes
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees all the quotes in the library, with their sources.
Acceptance:
- The "Quotes" page lists each markdown block quote: one or more lines in sequence that start with `> `.
- The lines of one block quote show as one quote, without the `> `.
- Each quote shows its document title, and the heading above it if there is one.
- A library with no block quotes shows "No quotes".
- Tests: tests/test_quotes.py passes.

## C49 acronyms
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user sees each acronym in the library and what it means.
Acceptance:
- The "Acronyms" page lists each word of 2 to 6 capital letters, sorted from A to Z, with its count.
- If the library contains the long form before the acronym in brackets, for example "retrieval-augmented generation (RAG)", the page shows the long form.
- An acronym with no long form shows "Not defined".
- A library with no acronyms shows "No acronyms".
- Tests: tests/test_acronyms.py passes.

## C50 code-blocks
Size: S | Parallel safe: yes | Level: L7 (orchestrator) | Needs: C02
Outcome: A user finds the code examples in their notes.
Acceptance:
- The "Code blocks" page lists each fenced code block (between two lines of three backticks), grouped by language.
- The language is the word after the first three backticks. A block with no word is in the group "text".
- Each block shows its document title and its code. The page escapes the code (convention 7).
- A library with no code blocks shows "No code blocks".
- Tests: tests/test_code_blocks.py passes.
