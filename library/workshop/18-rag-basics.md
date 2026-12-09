# RAG Basics

## What RAG is
Retrieval-augmented generation (RAG) answers a question from your own text. A RAG system first finds relevant text in a document library. Then it asks a language model to write an answer from that text.

## The main parts
- Passages. The system splits each document into short pieces of text called passages. A passage is often one to a few paragraphs.
- Retrieval. The system searches the passages and selects the best matches for the question.
- Generation. The model reads the question and the selected passages and writes an answer.
- Citations. The answer names the passages that support each statement.

## Why citations matter
A model can invent an answer that sounds true. A citation links a statement to a passage. The reader can open the passage and check the statement. If a statement has no passage, the reader sees that it has no support. The system can also tell the model to answer only from the passages and to say "not found" when the passages do not answer the question.

## Limit
The answer is only as good as the retrieval. If retrieval does not find the right passage, the model has no correct source. So ask: did the search find the passage that answers the question?
