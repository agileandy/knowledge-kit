"""Card C08 library: the library page."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library


class LibraryPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "b.md").write_text("# Beta\nFirst line.\nSecond line.", encoding="utf-8")
        (self.config.library_dir / "a.md").write_text("# Alpha\nAlpha text.", encoding="utf-8")
        library.ingest_folder(self.config.data_dir, self.config.library_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def request(self, method="GET", query=None, form=None):
        request = Request(method=method, path="/library", query=query or {}, form=form or {}, config=self.config)
        return self.app.dispatch(request)

    def doc_id(self, title):
        return next(d["id"] for d in library.list_all(self.config.data_dir) if d["title"] == title)

    def test_lists_documents_sorted_by_title_with_path_and_count(self):
        body = self.request().body
        self.assertLess(body.index("Alpha"), body.index("Beta"))
        self.assertIn("b.md", body)
        self.assertIn("1 passages", body)

    def test_opens_a_document_with_its_full_text(self):
        body = self.request(query={"id": self.doc_id("Beta")}).body
        self.assertIn("First line.\nSecond line.", body)

    def test_remove_asks_for_confirmation_first(self):
        doc_id = self.doc_id("Alpha")
        body = self.request("POST", form={"action": "remove", "id": doc_id}).body
        self.assertIn("confirm", body.lower())
        self.assertIsNotNone(library.get(self.config.data_dir, doc_id))

    def test_remove_with_confirmation_keeps_the_file(self):
        doc_id = self.doc_id("Alpha")
        self.request("POST", form={"action": "remove", "id": doc_id, "confirm": "yes"})
        self.assertIsNone(library.get(self.config.data_dir, doc_id))
        self.assertTrue((self.config.library_dir / "a.md").is_file())

    def test_unknown_document_gives_404(self):
        self.assertEqual(self.request(query={"id": "nothing"}).status, 404)


if __name__ == "__main__":
    unittest.main()
