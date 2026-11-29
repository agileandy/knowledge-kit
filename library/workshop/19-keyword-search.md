# Keyword Search

## How keyword search works
Keyword search finds passages that contain the words of the query. It counts the words in each passage. It gives a higher score to a passage that has more of the query words.

## TF-IDF and BM25
TF-IDF means term frequency times inverse document frequency. A word scores high if it appears often in one passage and rarely in the other passages. BM25 is a newer score with the same idea. It also reduces the gain from many repeats of one word and it adjusts for the length of the passage.

## Common words
Common words, such as "the" and "of", appear in almost all passages. They do not help to tell passages apart. TF-IDF and BM25 give them a very low weight. Some systems remove them as stop words.

## No embedding model needed
Keyword search uses only the text. It needs no embedding model. This makes it small, fast and simple to build.

## What embeddings add
An embedding is a list of numbers that represents the meaning of a text. Embeddings find passages with the same meaning but different words. For example, "car" and "automobile" give close embeddings. Keyword search does not match these words.
