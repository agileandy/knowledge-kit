"""Card C15 terms: the Terms page. See BACKLOG.md."""

import re
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import terms


class TopTermsTest(unittest.TestCase):
    def test_counts_words_without_common_words_or_digits(self):
        counts = terms.top_terms(["The cat and the Cat sat in 2024.", "cat 99 sat r2d2"])
        self.assertEqual(counts, [("cat", 3), ("sat", 2), ("r2d2", 1)])

    def test_gives_a_maximum_of_50_words(self):
        text = " ".join(f"word{chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(60))
        self.assertEqual(len(terms.top_terms([text])), 50)

    def test_ties_are_sorted_by_word(self):
        self.assertEqual(terms.top_terms(["pear apple"]), [("apple", 1), ("pear", 1)])

    def test_sizes_are_1_to_5_by_frequency(self):
        sizes = terms.font_sizes([("a", 100), ("b", 75), ("c", 50), ("d", 25), ("e", 1)])
        self.assertEqual(sizes, {"a": 5, "b": 4, "c": 3, "d": 2, "e": 1})

    def test_equal_counts_give_the_largest_size(self):
        self.assertEqual(terms.font_sizes([("a", 2), ("b", 2)]), {"a": 5, "b": 5})


class TermsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "one.md").write_text(
            "# Gardens\nThe garden has roses. Roses in 1999 and roses <b>bold</b>.", encoding="utf-8"
        )
        (self.config.library_dir / "two.md").write_text("# Notes\ngarden tools", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        response = self.app.dispatch(Request(path="/terms", query={}, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_terms_is_in_the_menu(self):
        self.assertIn(("/terms", "Terms"), self.app.menu)

    def test_each_word_links_to_search(self):
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('href="/search?q=roses"', body)
        self.assertIn('href="/search?q=garden"', body)

    def test_common_words_and_years_are_not_shown(self):
        _, body = self.get()
        self.assertNotIn("q=the", body)
        self.assertNotIn("1999", body)

    def test_font_size_shows_the_frequency(self):
        _, body = self.get()
        self.assertRegex(body, r'class="size-5"[^>]*><a href="/search\?q=roses"')
        self.assertRegex(body, r'class="size-1"[^>]*><a href="/search\?q=tools"')

    def test_html_in_documents_is_escaped(self):
        (self.config.library_dir / "three.md").write_text("<script>", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        _, body = self.get()
        self.assertNotIn("<script>", body)
        self.assertNotIn("<b>", body)

    def test_removed_document_is_not_counted(self):
        library.remove(self.config.data_dir, library.document_id("one.md"))
        _, body = self.get()
        self.assertNotIn("roses", body)
        self.assertIn("q=tools", body)

    def test_missing_file_shows_a_message_and_the_page_works(self):
        (self.config.library_dir / "two.md").unlink()
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', body)
        self.assertIn("q=roses", body)
        self.assertNotIn("q=tools", body)

    def test_empty_library_shows_a_message(self):
        for doc in library.list_all(self.config.data_dir):
            library.remove(self.config.data_dir, doc["id"])
        _, body = self.get()
        self.assertIn("The library is empty", body)
        self.assertIsNone(re.search(r"/search\?q=", body))


if __name__ == "__main__":
    unittest.main()
