"""Card C43 phrase: the Phrase page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import phrase


class FindTest(unittest.TestCase):
    def test_ignores_case_and_extra_spaces(self):
        self.assertTrue(phrase.contains("The Art   of\nwar", "art of  WAR"))

    def test_does_not_match_part_of_a_word(self):
        self.assertFalse(phrase.contains("Start here", "art"))
        self.assertFalse(phrase.contains("artist", "art"))
        self.assertTrue(phrase.contains("Modern art.", "art"))

    def test_phrase_with_punctuation_is_exact(self):
        self.assertTrue(phrase.contains("Use C++ today", "c++"))
        self.assertFalse(phrase.contains("Use c-- today", "c++"))

    def test_highlight_makes_each_match_bold_and_escapes_text(self):
        result = phrase.highlight("<b>Art</b> and art", "art")
        self.assertEqual(result, "&lt;b&gt;<strong>Art</strong>&lt;/b&gt; and <strong>art</strong>")

    def test_matches_lists_passages_with_titles(self):
        documents = [
            {"id": "1", "title": "One", "passages": ["red apple", "green pear"]},
            {"id": "2", "title": "Two", "passages": ["a Red  Apple pie"]},
        ]
        found = phrase.matches(documents, "red apple")
        self.assertEqual([(m["title"], m["passage"]) for m in found], [("One", "red apple"), ("Two", "a Red  Apple pie")])


class PhrasePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "one.md").write_text(
            "# Gardens\nThe rose garden is <b>open</b>. Start the art tour.", encoding="utf-8"
        )
        (self.config.library_dir / "two.md").write_text("# Notes\nA ROSE   GARDEN in spring.", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, query):
        response = self.app.dispatch(Request(path="/phrase", query=query, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_phrase_is_in_the_menu(self):
        self.assertIn(("/phrase", "Phrase"), self.app.menu)

    def test_page_has_a_text_field(self):
        response, body = self.get({})
        self.assertEqual(response.status, 200)
        self.assertIn('<input type="text" name="q"', body)
        self.assertNotIn('class="error"', body)

    def test_lists_matching_passages_with_titles_and_count(self):
        _, body = self.get({"q": "rose garden"})
        self.assertIn("Gardens", body)
        self.assertIn("Notes", body)
        self.assertIn("2 matches", body)
        self.assertIn("<strong>rose garden</strong>", body)
        self.assertIn("<strong>ROSE GARDEN</strong>", body)

    def test_one_match_uses_singular(self):
        _, body = self.get({"q": "art tour"})
        self.assertIn("1 match", body)
        self.assertNotIn("1 matches", body)

    def test_part_of_a_word_does_not_match(self):
        _, body = self.get({"q": "tar"})
        self.assertIn("No passages contain this phrase", body)

    def test_empty_phrase_shows_an_error(self):
        _, body = self.get({"q": "   "})
        self.assertIn('class="error"', body)

    def test_document_text_is_escaped(self):
        _, body = self.get({"q": "open"})
        self.assertNotIn("<b>", body)
        self.assertIn("&lt;b&gt;<strong>open</strong>&lt;/b&gt;", body)

    def test_phrase_is_escaped_in_the_form(self):
        _, body = self.get({"q": '"><script>'})
        self.assertNotIn("<script>", body)

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, library.document_id("two.md"))
        _, body = self.get({"q": "rose garden"})
        self.assertNotIn("Notes", body)
        self.assertIn("1 match", body)


if __name__ == "__main__":
    unittest.main()
