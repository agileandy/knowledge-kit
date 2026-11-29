"""Card C06 import-url. The tests use a saved HTML file, not the network."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import import_url

FIXTURE = (Path(__file__).parent / "fixtures" / "page.html").read_text(encoding="utf-8")
URL = "https://example.com/headless"


class ImportUrlTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, url):
        request = Request(method="POST", path="/import-url", form={"url": url}, config=self.config)
        return App().dispatch(request)

    def test_document_has_the_page_title_and_text_without_tags(self):
        document = import_url.page_to_document(URL, FIXTURE)
        self.assertEqual(document["title"], "Headless mode explained")
        text = " ".join(passage["text"] for passage in document["passages"])
        self.assertIn("A script starts the agent with a prompt.", text)
        self.assertIn("input & then stops.", text)
        self.assertNotIn("<p>", text)
        self.assertNotIn("console.log", text)
        self.assertNotIn("color: red", text)

    def test_page_adds_the_web_page_to_the_library(self):
        with mock.patch.object(import_url, "fetch", return_value=FIXTURE):
            body = self.post(URL).body
        self.assertIn("Added", body)
        documents = library.list_all(self.config.data_dir)
        self.assertEqual([(d["title"], d["path"]) for d in documents], [("Headless mode explained", URL)])

    def test_page_that_does_not_load_shows_an_error_and_changes_nothing(self):
        with mock.patch.object(import_url, "fetch", side_effect=OSError("no route to host")):
            body = self.post(URL).body
        self.assertIn("no route to host", body)
        self.assertEqual(library.list_all(self.config.data_dir), [])

    def test_only_web_addresses_are_accepted(self):
        body = self.post("file:///etc/passwd").body
        self.assertIn("Use an address that starts with http:// or https://", body)
        self.assertEqual(library.list_all(self.config.data_dir), [])


if __name__ == "__main__":
    unittest.main()
