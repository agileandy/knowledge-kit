"""Card C06 import-url. See BACKLOG.md. The tests use a saved HTML file, not the network."""

import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import import_url

FIXTURE = Path(__file__).parent / "fixtures" / "import_page.html"
URL = "https://example.com/rag/basics.html"


def saved_page(url, timeout):
    return FIXTURE.read_text(encoding="utf-8")


def failed_page(url, timeout):
    raise urllib.error.URLError("no route to host")


class HtmlToTextTest(unittest.TestCase):
    def setUp(self):
        self.title, self.text = import_url.html_to_text(FIXTURE.read_text(encoding="utf-8"))

    def test_keeps_the_page_title(self):
        self.assertEqual(self.title, "Retrieval & Generation Basics")

    def test_removes_the_tags(self):
        self.assertNotIn("<", self.text.replace("<by number>", ""))
        self.assertNotIn("<strong>", self.text)
        self.assertIn("finds passages in a library.", self.text)

    def test_removes_script_and_style_text(self):
        self.assertNotIn("secretScript", self.text)
        self.assertNotIn("secret-style", self.text)

    def test_decodes_entities(self):
        self.assertIn("cites each passage <by number>.", self.text)

    def test_block_tags_make_new_lines(self):
        self.assertIn("Keyword search\nCitations", self.text)

    def test_no_title_tag_uses_the_first_heading(self):
        title, _ = import_url.html_to_text("<html><body><h1>Heading only</h1><p>Text</p></body></html>")
        self.assertEqual(title, "Heading only")

    def test_no_title_and_no_heading_gives_empty_title(self):
        title, text = import_url.html_to_text("<p>Just text</p>")
        self.assertEqual(title, "")
        self.assertEqual(text, "Just text")


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.app = App([import_url])

    def tearDown(self):
        self.temp.cleanup()

    def post(self, url):
        return self.app.dispatch(Request(method="POST", path="/import-url", form={"url": url}, config=self.config))

    def test_page_has_an_address_field_and_an_add_button(self):
        response = self.app.dispatch(Request(path="/import-url", config=self.config))
        self.assertEqual(response.status, 200)
        self.assertIn('name="url"', response.body)
        self.assertIn(">Add</button>", response.body)

    def test_menu_title_is_import(self):
        self.assertIn(("/import-url", "Import"), self.app.menu)

    def test_import_adds_a_document_with_title_and_passages(self):
        with mock.patch.object(import_url, "fetch", saved_page):
            response = self.post(URL)
        self.assertEqual(response.status, 200)
        [document] = library.list_all(self.config.data_dir)
        self.assertEqual(document["title"], "Retrieval & Generation Basics")
        self.assertTrue(document["passages"])
        joined = " ".join(document["passages"])
        self.assertIn("Retrieval-augmented generation finds passages", joined)
        self.assertNotIn("<strong>", joined)
        self.assertNotIn("secretScript", joined)
        self.assertIn("citations", document)
        self.assertIn("Retrieval &amp; Generation Basics", response.body)

    def test_import_saves_a_file_in_the_library_folder(self):
        with mock.patch.object(import_url, "fetch", saved_page):
            self.post(URL)
        [document] = library.list_all(self.config.data_dir)
        path = self.config.library_dir / document["path"]
        self.assertTrue(path.is_file())
        self.assertTrue(document["path"].startswith("imported/"))
        self.assertIn(URL, path.read_text(encoding="utf-8"))

    def test_import_survives_a_new_ingest_with_no_duplicate(self):
        with mock.patch.object(import_url, "fetch", saved_page):
            self.post(URL)
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.assertEqual(len(library.list_all(self.config.data_dir)), 1)

    def test_same_address_two_times_gives_one_document(self):
        with mock.patch.object(import_url, "fetch", saved_page):
            self.post(URL)
            self.post(URL)
        self.assertEqual(len(library.list_all(self.config.data_dir)), 1)

    def test_page_that_does_not_load_shows_an_error_and_library_does_not_change(self):
        library.add(self.config.data_dir, {"id": "x", "title": "X", "path": "x.md", "passages": ["x"]})
        before = library.list_all(self.config.data_dir)
        with mock.patch.object(import_url, "fetch", failed_page):
            response = self.post(URL)
        self.assertIn('class="error"', response.body)
        self.assertIn("could not load", response.body)
        self.assertEqual(library.list_all(self.config.data_dir), before)
        self.assertFalse((self.config.library_dir / "imported").exists())

    def test_address_that_is_not_http_shows_an_error(self):
        called = []
        with mock.patch.object(import_url, "fetch", lambda url, timeout: called.append(url)):
            response = self.post("file:///etc/passwd")
        self.assertIn('class="error"', response.body)
        self.assertEqual(called, [])
        self.assertEqual(library.list_all(self.config.data_dir), [])

    def test_empty_address_shows_an_error(self):
        response = self.post("   ")
        self.assertIn('class="error"', response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])

    def test_page_with_no_text_shows_an_error(self):
        with mock.patch.object(import_url, "fetch", lambda url, timeout: "<html><script>x()</script></html>"):
            response = self.post(URL)
        self.assertIn('class="error"', response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])

    def test_error_text_is_escaped(self):
        def bad(url, timeout):
            raise urllib.error.URLError("<b>bad</b>")

        with mock.patch.object(import_url, "fetch", bad):
            response = self.post(URL)
        self.assertNotIn("<b>bad</b>", response.body)
        self.assertIn("&lt;b&gt;bad&lt;/b&gt;", response.body)


if __name__ == "__main__":
    unittest.main()
