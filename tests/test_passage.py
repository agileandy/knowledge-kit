"""Card C11 passage: one passage in its context. See BACKLOG.md."""

import html
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import passage


def numbered_words(start: int, count: int) -> str:
    return " ".join(f"w{n}" for n in range(start, start + count))


class PassagePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        # 200 words with size 80 and overlap 20 give more than 2 passages.
        text = "# Long <b>doc</b>\n## Part\n" + numbered_words(0, 200)
        (self.config.library_dir / "long.md").write_text(text, encoding="utf-8")
        (self.config.library_dir / "short.md").write_text("# Short\nonly one passage", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.long = library.get(self.config.data_dir, library.document_id("long.md"))
        self.short = library.get(self.config.data_dir, library.document_id("short.md"))
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, **query):
        return self.app.dispatch(Request(path="/passage", query=query, config=self.config))

    def escaped(self, index):
        return html.escape(self.long["passages"][index])

    def test_fixture_has_more_than_two_passages(self):
        self.assertGreater(len(self.long["passages"]), 2)

    def test_passage_id_is_doc_id_and_index(self):
        self.assertEqual(passage.passage_id("abc", 2), "abc:2")
        self.assertEqual(passage.parse_id("abc:2"), ("abc", 2))

    def test_bad_ids_do_not_parse(self):
        for bad in ("", "abc", "abc:", "abc:x", ":1", "abc:-1"):
            self.assertIsNone(passage.parse_id(bad), bad)

    def test_page_shows_the_passage_and_its_citation(self):
        response = self.get(id=passage.passage_id(self.long["id"], 1))
        self.assertEqual(response.status, 200)
        self.assertIn(self.escaped(1), response.body)
        self.assertIn("Long &lt;b&gt;doc&lt;/b&gt; &gt; Part, line", response.body)
        self.assertNotIn("<b>doc</b>", response.body)

    def test_page_shows_the_passage_before_and_after(self):
        body = self.get(id=passage.passage_id(self.long["id"], 1)).body
        before, current, after = (body.index(self.escaped(i)) for i in (0, 1, 2))
        self.assertLess(before, current)
        self.assertLess(current, after)
        self.assertIn("Before", body)
        self.assertIn("After", body)

    def test_first_passage_has_no_passage_before(self):
        body = self.get(id=passage.passage_id(self.long["id"], 0)).body
        self.assertIn("No passage before", body)
        self.assertIn(self.escaped(1), body)

    def test_last_passage_has_no_passage_after(self):
        last = len(self.long["passages"]) - 1
        body = self.get(id=passage.passage_id(self.long["id"], last)).body
        self.assertIn("No passage after", body)
        self.assertIn(self.escaped(last - 1), body)

    def test_page_links_to_the_full_document(self):
        body = self.get(id=passage.passage_id(self.short["id"], 0)).body
        self.assertIn(f'href="/library?id={self.short["id"]}"', body)

    def test_page_is_not_in_the_menu(self):
        self.assertNotIn("/passage", [href for href, _ in self.app.menu])

    def test_unknown_ids_show_not_found(self):
        ids = ["", "nope", "nope:0", f'{self.short["id"]}:5', f'{self.short["id"]}:x']
        for bad in ids:
            response = self.get(id=bad)
            self.assertEqual(response.status, 404, bad)
            self.assertIn("Passage not found", response.body)

    def test_missing_id_shows_not_found(self):
        response = self.get()
        self.assertEqual(response.status, 404)
        self.assertIn("Passage not found", response.body)

    def test_removed_document_shows_not_found(self):
        library.remove(self.config.data_dir, self.short["id"])
        response = self.get(id=passage.passage_id(self.short["id"], 0))
        self.assertEqual(response.status, 404)

    def test_passage_text_is_escaped(self):
        library.add(self.config.data_dir, {
            "id": "x", "title": "X", "path": "x.md", "passages": ["a <script>bad</script> b"], "citations": [],
        })
        body = self.get(id="x:0").body
        self.assertIn("&lt;script&gt;bad&lt;/script&gt;", body)
        self.assertNotIn("<script>bad", body)


if __name__ == "__main__":
    unittest.main()
