"""Card C48 quotes: the Quotes page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit import html
from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import quotes

ESSAY = """Intro text.
> A quote with no heading.

# Part <i>one</i>
Some text.
> First line of the quote
> second line of the quote.
Text after.

## Detail
>Not a quote: no space after the marker.
> Quote <b>two</b>.

```
> not a quote, in a code block
```
"""


class QuotesTest(unittest.TestCase):
    def test_quotes_give_heading_and_text_in_order(self):
        self.assertEqual(
            quotes.quotes(ESSAY),
            [
                (None, "A quote with no heading."),
                ("Part <i>one</i>", "First line of the quote\nsecond line of the quote."),
                ("Detail", "Quote <b>two</b>."),
            ],
        )

    def test_a_blank_line_ends_a_quote(self):
        self.assertEqual(quotes.quotes("> one\n\n> two"), [(None, "one"), (None, "two")])

    def test_a_bare_marker_line_is_a_blank_line_in_the_same_quote(self):
        self.assertEqual(quotes.quotes("> one\n>\n> two"), [(None, "one\n\ntwo")])

    def test_text_with_no_quotes_gives_an_empty_list(self):
        self.assertEqual(quotes.quotes("plain text\n# Heading"), [])


class QuotesPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "essay.md").write_text(ESSAY, encoding="utf-8")
        (self.config.library_dir / "plain.txt").write_text("no quotes here", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        return self.app.dispatch(Request(path="/quotes", query={}, config=self.config))

    def title(self, path):
        return library.get(self.config.data_dir, library.document_id(path))["title"]

    def test_quotes_is_in_the_menu(self):
        self.assertIn(("/quotes", "Quotes"), self.app.menu)

    def test_page_lists_each_quote_without_the_marker(self):
        body = self.get().body
        self.assertIn("A quote with no heading.", body)
        self.assertIn("First line of the quote", body)
        self.assertIn("second line of the quote.", body)
        self.assertNotIn("&gt; First line", body)
        self.assertNotIn("not a quote, in a code block", body)
        self.assertNotIn("Not a quote: no space", body)

    def test_lines_of_one_quote_are_in_one_quote(self):
        body = self.get().body
        self.assertEqual(body.count("<blockquote"), 3)

    def test_each_quote_shows_its_document_title_and_heading(self):
        body = self.get().body
        self.assertIn(html.escape(self.title("essay.md")), body)
        self.assertIn("Part &lt;i&gt;one&lt;/i&gt;", body)
        self.assertIn("Detail", body)

    def test_quote_text_is_escaped(self):
        body = self.get().body
        self.assertIn("Quote &lt;b&gt;two&lt;/b&gt;.", body)
        self.assertNotIn("<b>two</b>", body)

    def test_library_with_no_quotes_shows_no_quotes(self):
        library.remove(self.config.data_dir, library.document_id("essay.md"))
        self.assertIn("No quotes", self.get().body)

    def test_removed_document_quotes_are_not_shown(self):
        library.remove(self.config.data_dir, library.document_id("essay.md"))
        self.assertNotIn("A quote with no heading.", self.get().body)

    def test_missing_file_shows_an_error_message(self):
        (self.config.library_dir / "essay.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("No quotes", response.body)


if __name__ == "__main__":
    unittest.main()
