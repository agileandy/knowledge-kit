"""Card C44 urls: the Links page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import urls


class FindLinksTest(unittest.TestCase):
    def test_markdown_link_gives_text_and_address(self):
        self.assertEqual(
            urls.find_links("See [the docs](https://example.com/docs) now."),
            [("https://example.com/docs", "the docs", 1)],
        )

    def test_bare_address_gives_address_only(self):
        self.assertEqual(urls.find_links("Go to http://example.org/a."), [("http://example.org/a", "", 1)])

    def test_repeated_address_shows_one_time_with_its_count(self):
        text = "https://a.com and https://a.com, then [A](https://a.com)"
        self.assertEqual(urls.find_links(text), [("https://a.com", "A", 3)])

    def test_order_is_the_first_occurrence(self):
        text = "https://b.com then https://a.com then https://b.com"
        self.assertEqual(urls.find_links(text), [("https://b.com", "", 2), ("https://a.com", "", 1)])

    def test_other_schemes_are_not_links(self):
        self.assertEqual(urls.find_links("ftp://x.com mailto:a@b.com [x](/local) www.example.com"), [])

    def test_address_in_brackets_or_angle_brackets(self):
        self.assertEqual(
            urls.find_links("(see https://a.com/x) <https://b.com>"),
            [("https://a.com/x", "", 1), ("https://b.com", "", 1)],
        )


class LinksPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "one.md").write_text(
            "# Gardens\nRead [Rose <b>care</b>](https://roses.example/care) and https://roses.example/care.\n"
            "Also https://seeds.example/?a=1&b=2\n",
            encoding="utf-8",
        )
        (self.config.library_dir / "two.md").write_text("# Notes\nNo links here.\n", encoding="utf-8")
        (self.config.library_dir / "three.md").write_text("# Apples\nhttp://apples.example\n", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        response = self.app.dispatch(Request(path="/urls", query={}, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_links_is_in_the_menu(self):
        self.assertIn(("/urls", "Links"), self.app.menu)

    def test_links_are_grouped_by_document_title(self):
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("Gardens", body)
        self.assertIn("Apples", body)
        self.assertNotIn("Notes", body)
        self.assertLess(body.index("Apples"), body.index("Gardens"))
        self.assertLess(body.index("Gardens"), body.index("https://seeds.example"))
        self.assertLess(body.index("apples.example"), body.index("Gardens"))

    def test_markdown_link_shows_text_and_address_with_count(self):
        _, body = self.get()
        self.assertIn("Rose &lt;b&gt;care&lt;/b&gt;", body)
        self.assertEqual(body.count("https://roses.example/care</"), 1)
        self.assertIn("2 times", body)

    def test_text_is_escaped(self):
        _, body = self.get()
        self.assertNotIn("<b>", body)
        self.assertIn("https://seeds.example/?a=1&amp;b=2", body)

    def test_page_does_not_open_addresses(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            self.get()
        urlopen.assert_not_called()

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, library.document_id("one.md"))
        _, body = self.get()
        self.assertNotIn("roses.example", body)
        self.assertIn("apples.example", body)

    def test_missing_file_shows_a_message_and_the_page_works(self):
        (self.config.library_dir / "three.md").unlink()
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', body)
        self.assertIn("roses.example", body)

    def test_no_addresses_shows_no_links(self):
        library.remove(self.config.data_dir, library.document_id("one.md"))
        library.remove(self.config.data_dir, library.document_id("three.md"))
        _, body = self.get()
        self.assertIn("No links", body)

    def test_empty_library_shows_no_links(self):
        for doc in library.list_all(self.config.data_dir):
            library.remove(self.config.data_dir, doc["id"])
        _, body = self.get()
        self.assertIn("No links", body)


if __name__ == "__main__":
    unittest.main()
