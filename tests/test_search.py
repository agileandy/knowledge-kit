import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, search


class SearchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, path, title, text):
        library.add(self.config.data_dir, library.make_document(path, title, text))

    def find(self, query, **options):
        return search.search(self.config.data_dir, query, **options)

    def test_best_match_is_first(self):
        self.add("a.md", "Cooking", "Bread needs flour and water.")
        self.add("b.md", "Agents", "An agent runs tests. The agent edits code. Agents loop.")
        self.add("c.md", "Mixed", "One agent reads a recipe.")
        results = self.find("agent")
        self.assertEqual([r["title"] for r in results], ["Agents", "Mixed"])
        self.assertGreater(results[0]["score"], results[1]["score"])

    def test_upper_and_lower_case_match(self):
        self.add("a.md", "Harness", "The HARNESS runs agents.")
        self.assertEqual(len(self.find("harness")), 1)

    def test_common_words_do_not_match(self):
        self.add("a.md", "A", "The agent and the harness.")
        self.assertEqual(self.find("the and is"), [])

    def test_gives_a_maximum_of_ten_results(self):
        for number in range(15):
            self.add(f"{number}.md", f"Doc {number}", f"passage about search number {number}")
        self.assertEqual(len(self.find("search")), 10)

    def test_result_has_the_passage_text_and_document(self):
        self.add("a.md", "Harness", "The harness runs agents.")
        result = self.find("harness")[0]
        self.assertEqual(result["text"], "The harness runs agents.")
        self.assertEqual(result["document_id"], library.list_all(self.config.data_dir)[0]["id"])

    def page(self, **query):
        return App().dispatch(Request(path="/search", query=query, config=self.config)).body

    def test_page_asks_for_a_query(self):
        self.assertIn("Type a query", self.page())

    def test_page_says_when_there_are_no_results(self):
        self.add("a.md", "A", "Some words.")
        self.assertIn("No results", self.page(q="nothing"))

    def test_page_shows_the_citation(self):
        """Card C04 citations."""
        self.add("a.md", "Guide", "\n# Harness\nThe harness runs agents.")
        self.assertIn("Guide &gt; Harness, line 2", self.page(q="harness"))

    def test_result_has_the_citation_fields(self):
        """Card C04 citations."""
        self.add("a.md", "Guide", "# Harness\nThe harness runs agents.")
        result = self.find("harness")[0]
        self.assertEqual((result["section"], result["line"]), ("Harness", 1))

    def test_page_shows_escaped_results(self):
        self.add("a.md", "Tags <b>", "The <script> harness.")
        body = self.page(q="harness")
        self.assertIn("Tags &lt;b&gt;", body)
        self.assertNotIn("<script>", body)


if __name__ == "__main__":
    unittest.main()
