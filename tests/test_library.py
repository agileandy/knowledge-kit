"""Card C02 ingest. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store
from kit.core.passages import split_passages


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.library_dir = root / "library"
        self.data_dir = root / "data"
        self.library_dir.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, relative, text):
        path = self.library_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def ingest(self):
        return library.ingest(self.library_dir, self.data_dir)

    def test_ingest_reads_md_and_txt_files_in_subfolders(self):
        self.write("a.md", "# A\ntext")
        self.write("notes/b.txt", "plain text")
        self.write("notes/deep/c.md", "# C\nmore")
        self.write("image.png", "not a document")
        self.ingest()
        paths = sorted(doc["path"] for doc in library.list_all(self.data_dir))
        self.assertEqual(paths, ["a.md", "notes/b.txt", "notes/deep/c.md"])

    def test_document_has_id_title_path_and_passages(self):
        text = "# Title\n" + " ".join(f"w{n}" for n in range(200))
        self.write("doc.md", text)
        self.ingest()
        [doc] = library.list_all(self.data_dir)
        self.assertTrue(doc["id"])
        self.assertEqual(doc["title"], "Title")
        self.assertEqual(doc["path"], "doc.md")
        self.assertEqual(doc["passages"], split_passages(text))

    def test_title_is_the_first_markdown_heading(self):
        self.write("doc.md", "Intro line\n\n## Second level first\n# Top later\n")
        self.ingest()
        self.assertEqual(library.list_all(self.data_dir)[0]["title"], "Second level first")

    def test_title_is_the_file_name_when_there_is_no_heading(self):
        self.write("my-notes.txt", "no heading here\n#hashtag is not a heading")
        self.ingest()
        self.assertEqual(library.list_all(self.data_dir)[0]["title"], "my-notes")

    def test_ingest_two_times_gives_no_duplicates(self):
        self.write("a.md", "# A")
        self.write("b.md", "# B")
        self.ingest()
        self.ingest()
        self.assertEqual(len(library.list_all(self.data_dir)), 2)

    def test_ingest_again_updates_a_changed_document(self):
        path = self.write("a.md", "# Old")
        self.ingest()
        path.write_text("# New", encoding="utf-8")
        self.ingest()
        [doc] = library.list_all(self.data_dir)
        self.assertEqual(doc["title"], "New")

    def test_library_saves_to_library_json(self):
        self.write("a.md", "# A")
        self.ingest()
        saved = store.load(self.data_dir, "library", {})
        self.assertEqual(len(saved["documents"]), 1)

    def test_add_get_and_remove(self):
        doc = {"id": "x1", "title": "X", "path": "x.md", "passages": ["x"]}
        library.add(self.data_dir, doc)
        self.assertEqual(library.get(self.data_dir, "x1"), doc)
        self.assertTrue(library.remove(self.data_dir, "x1"))
        self.assertIsNone(library.get(self.data_dir, "x1"))
        self.assertEqual(library.list_all(self.data_dir), [])

    def test_add_with_the_same_id_replaces_the_document(self):
        library.add(self.data_dir, {"id": "x1", "title": "Old", "path": "x.md", "passages": []})
        library.add(self.data_dir, {"id": "x1", "title": "New", "path": "x.md", "passages": []})
        self.assertEqual([doc["title"] for doc in library.list_all(self.data_dir)], ["New"])

    def test_remove_an_unknown_id_returns_false(self):
        self.assertFalse(library.remove(self.data_dir, "missing"))

    def test_ingest_a_missing_folder_gives_an_empty_library(self):
        self.assertEqual(library.ingest(self.library_dir / "missing", self.data_dir), 0)


class IngestPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "a.md").write_text("# <b>A</b>", encoding="utf-8")
        (self.config.library_dir / "b.txt").write_text("text", encoding="utf-8")
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def request(self, method, path):
        return self.app.dispatch(Request(method=method, path=path, config=self.config))

    def test_home_page_has_an_ingest_button(self):
        body = self.request("GET", "/").body
        self.assertIn('action="/ingest"', body)
        self.assertIn("Ingest</button>", body)

    def test_post_to_ingest_fills_the_library(self):
        response = self.request("POST", "/ingest")
        self.assertEqual(response.status, 200)
        self.assertIn("2 documents", response.body)
        self.assertIn("2 documents", self.request("GET", "/").body)

    def test_ingest_page_escapes_document_titles(self):
        body = self.request("POST", "/ingest").body
        self.assertNotIn("<b>A</b>", body)


if __name__ == "__main__":
    unittest.main()
