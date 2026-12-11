"""Card C46 questions: the Questions page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import questions

NOTES = """# Notes on RAG
## Why use RAG?
RAG finds passages. Does it help? Yes! Is it <b>fast</b>?
- What is a chunk?
This line has no question.
```
Is this code?
```
Does it help?
Where does the
line break go?
"""


class QuestionsTest(unittest.TestCase):
    def test_sentences_that_end_with_a_question_mark_in_order(self):
        self.assertEqual(
            questions.questions(NOTES),
            [
                "Why use RAG?",
                "Does it help?",
                "Is it <b>fast</b>?",
                "What is a chunk?",
                "line break go?",
            ],
        )

    def test_a_line_in_a_code_block_is_not_a_sentence(self):
        self.assertNotIn("Is this code?", questions.questions(NOTES))

    def test_the_same_question_shows_one_time(self):
        self.assertEqual(questions.questions("Why? Why?\nWhy?"), ["Why?"])

    def test_text_with_no_questions_gives_an_empty_list(self):
        self.assertEqual(questions.questions("No questions here. None at all!"), [])

    def test_a_sentence_starts_after_full_stop_exclamation_and_question_mark(self):
        self.assertEqual(questions.questions("One. Two! Three? Four?"), ["Three?", "Four?"])


class QuestionsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "notes.md").write_text(NOTES, encoding="utf-8")
        (self.config.library_dir / "other.md").write_text("# Other\nWho wrote this?\n", encoding="utf-8")
        (self.config.library_dir / "plain.txt").write_text("No questions here.", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        return self.app.dispatch(Request(path="/questions", query={}, config=self.config))

    def title(self, path):
        return library.get(self.config.data_dir, library.document_id(path))["title"]

    def test_questions_is_in_the_menu(self):
        self.assertIn(("/questions", "Questions"), self.app.menu)

    def test_questions_are_grouped_by_document_title(self):
        body = self.get().body
        notes_at = body.index(self.title("notes.md"))
        other_at = body.index(self.title("other.md"))
        self.assertLess(notes_at, body.index("What is a chunk?"))
        self.assertLess(other_at, body.index("Who wrote this?"))
        self.assertEqual(body.count("Does it help?"), 1)

    def test_a_document_with_no_questions_is_not_on_the_page(self):
        self.assertNotIn(self.title("plain.txt"), self.get().body)

    def test_questions_are_escaped(self):
        body = self.get().body
        self.assertIn("Is it &lt;b&gt;fast&lt;/b&gt;?", body)
        self.assertNotIn("<b>fast</b>", body)

    def test_library_with_no_questions_shows_no_questions(self):
        library.remove(self.config.data_dir, library.document_id("notes.md"))
        library.remove(self.config.data_dir, library.document_id("other.md"))
        self.assertIn("No questions", self.get().body)

    def test_empty_library_shows_no_questions(self):
        for path in ("notes.md", "other.md", "plain.txt"):
            library.remove(self.config.data_dir, library.document_id(path))
        self.assertIn("No questions", self.get().body)

    def test_missing_file_shows_an_error_message(self):
        (self.config.library_dir / "notes.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("Who wrote this?", response.body)


if __name__ == "__main__":
    unittest.main()
