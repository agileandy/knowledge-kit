"""Card C12 outline: the Outline page. See BACKLOG.md."""

import re
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import outline

GUIDE = """# Guide <b>one</b>
Intro text.
## Install
### On Linux
## Use
```
# not a heading
```
#not a heading either
"""


class HeadingsTest(unittest.TestCase):
    def test_headings_gives_level_and_text_in_order(self):
        self.assertEqual(
            outline.headings(GUIDE),
            [(1, "Guide <b>one</b>"), (2, "Install"), (3, "On Linux"), (2, "Use")],
        )

    def test_text_with_no_headings_gives_an_empty_list(self):
        self.assertEqual(outline.headings("plain text\nmore text"), [])

    def test_closing_hashes_are_removed(self):
        self.assertEqual(outline.headings("## Title ##"), [(2, "Title")])


class OutlinePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "guide.md").write_text(GUIDE, encoding="utf-8")
        (self.config.library_dir / "plain.txt").write_text("no headings here", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, **query):
        return self.app.dispatch(Request(path="/outline", query=query, config=self.config))

    def test_outline_is_in_the_menu(self):
        self.assertIn(("/outline", "Outline"), self.app.menu)

    def test_list_page_links_to_each_document(self):
        body = self.get().body
        self.assertIn(f'href="/outline?id={library.document_id("guide.md")}"', body)
        self.assertIn(f'href="/outline?id={library.document_id("plain.txt")}"', body)

    def test_each_level_has_more_indent_than_the_level_above(self):
        body = self.get(id=library.document_id("guide.md")).body
        levels = [int(level) for level in re.findall(r'class="level-(\d)"', body)]
        self.assertEqual(levels, [1, 2, 3, 2])
        indents = {int(level): float(em) for level, em in re.findall(r'class="level-(\d)" style="margin-left:([\d.]+)em"', body)}
        self.assertLess(indents[1], indents[2])
        self.assertLess(indents[2], indents[3])

    def test_headings_are_escaped(self):
        body = self.get(id=library.document_id("guide.md")).body
        self.assertIn("Guide &lt;b&gt;one&lt;/b&gt;", body)
        self.assertNotIn("<b>one</b>", body)

    def test_document_with_no_headings_shows_no_headings(self):
        self.assertIn("No headings", self.get(id=library.document_id("plain.txt")).body)

    def test_unknown_document_shows_not_found(self):
        response = self.get(id="nope")
        self.assertEqual(response.status, 404)
        self.assertIn("Document not found", response.body)

    def test_missing_file_shows_an_error_message(self):
        (self.config.library_dir / "guide.md").unlink()
        response = self.get(id=library.document_id("guide.md"))
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)

    def test_empty_library_shows_a_message(self):
        library.remove(self.config.data_dir, library.document_id("guide.md"))
        library.remove(self.config.data_dir, library.document_id("plain.txt"))
        self.assertIn("The library is empty", self.get().body)


if __name__ == "__main__":
    unittest.main()
