"""Card C49 acronyms: the Acronyms page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import acronyms


class FindAcronymsTest(unittest.TestCase):
    def test_counts_words_of_2_to_6_capital_letters(self):
        counts = acronyms.count_acronyms(["RAG and RAG. An LLM, I, ABCDEFG, MP3, Rag, RAGs.", "LLM"])
        self.assertEqual(counts, {"RAG": 2, "LLM": 2})

    def test_long_form_before_the_acronym_in_brackets(self):
        text = "We use retrieval-augmented generation (RAG) here."
        self.assertEqual(acronyms.long_forms([text]), {"RAG": "retrieval-augmented generation"})

    def test_long_form_can_contain_small_words(self):
        text = "Data from the Bureau of Labor Statistics (BLS)."
        self.assertEqual(acronyms.long_forms([text]), {"BLS": "Bureau of Labor Statistics"})

    def test_words_that_do_not_match_the_letters_are_not_a_long_form(self):
        self.assertEqual(acronyms.long_forms(["See the notes (RAG)."]), {})

    def test_first_long_form_is_used(self):
        texts = ["large language model (LLM)", "little lemon muffin (LLM)"]
        self.assertEqual(acronyms.long_forms(texts), {"LLM": "large language model"})

    def test_rows_are_sorted_a_to_z(self):
        rows = acronyms.acronym_rows(["TDD and API and TDD", "application programming interface (API)"])
        self.assertEqual(rows, [("API", "application programming interface", 2), ("TDD", None, 2)])


class AcronymsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "one.md").write_text(
            "# AI notes\nretrieval-augmented generation (RAG) uses an LLM. RAG is good.", encoding="utf-8"
        )
        (self.config.library_dir / "two.md").write_text("# Delivery\nWe practise TDD daily.", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        response = self.app.dispatch(Request(path="/acronyms", query={}, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_acronyms_is_in_the_menu(self):
        self.assertIn(("/acronyms", "Acronyms"), self.app.menu)

    def test_page_lists_acronyms_a_to_z_with_counts(self):
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertRegex(body, r"(?s)LLM.*RAG.*TDD")
        self.assertRegex(body, r"(?s)<td>RAG</td>.*?<td>2</td>")
        self.assertRegex(body, r"(?s)<td>TDD</td>.*?<td>1</td>")

    def test_long_form_is_shown(self):
        _, body = self.get()
        self.assertIn("retrieval-augmented generation", body)

    def test_acronym_with_no_long_form_shows_not_defined(self):
        _, body = self.get()
        self.assertRegex(body, r"(?s)<td>TDD</td>\s*<td>Not defined</td>")

    def test_html_in_documents_is_escaped(self):
        (self.config.library_dir / "three.md").write_text("<b>bold</b> (BB) <script>", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        _, body = self.get()
        self.assertNotIn("<script>", body)
        self.assertNotIn("<b>", body)

    def test_removed_document_is_not_counted(self):
        library.remove(self.config.data_dir, library.document_id("one.md"))
        _, body = self.get()
        self.assertNotIn("RAG", body)
        self.assertIn("TDD", body)

    def test_missing_file_shows_a_message_and_the_page_works(self):
        (self.config.library_dir / "two.md").unlink()
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', body)
        self.assertIn("RAG", body)
        self.assertNotIn("<td>TDD</td>", body)

    def test_library_with_no_acronyms_shows_no_acronyms(self):
        for doc in library.list_all(self.config.data_dir):
            library.remove(self.config.data_dir, doc["id"])
            (self.config.library_dir / doc["path"]).unlink()
        (self.config.library_dir / "plain.md").write_text("# Plain\nno capitals here", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        _, body = self.get()
        self.assertIn("No acronyms", body)


if __name__ == "__main__":
    unittest.main()
