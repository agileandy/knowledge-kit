"""Card C22 export: download the library as a zip file. See BACKLOG.md."""

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import export, library


class ExportTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.config.library_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def ingest(self):
        library.ingest(self.config.library_dir, self.config.data_dir)

    def get(self, **query):
        return self.app.dispatch(Request(path="/export", query=query, config=self.config))

    def download(self) -> zipfile.ZipFile:
        response = self.get(download="1")
        self.assertEqual(response.status, 200)
        self.assertEqual(response.content_type, "application/zip")
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertIn(".zip", response.headers["Content-Disposition"])
        self.assertIsInstance(response.body, bytes)
        return zipfile.ZipFile(io.BytesIO(response.body))


class ExportPageTest(ExportTestCase):
    def test_export_is_in_the_menu(self):
        self.assertIn(("/export", "Export"), self.app.menu)

    def test_page_has_an_export_link_to_the_download(self):
        self.write("a.md", "# A\ntext")
        self.ingest()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('href="/export?download=1"', response.body)
        self.assertIn("1 documents", response.body)

    def test_empty_library_shows_a_message(self):
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("The library is empty", response.body)

    def test_missing_file_shows_an_error_on_the_page(self):
        self.write("keep.md", "kept")
        self.write("gone.md", "# Gone <b>\nlost")
        self.ingest()
        (self.config.library_dir / "gone.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("gone.md", response.body)


class ExportZipTest(ExportTestCase):
    def test_zip_has_each_document_as_markdown_and_library_json(self):
        self.write("alpha.md", "# Alpha\nThe first note.")
        self.write("notes/beta.txt", "Beta plain text.")
        self.ingest()
        with self.download() as archive:
            names = sorted(archive.namelist())
            self.assertEqual(names, ["documents/alpha.md", "documents/notes/beta.md", "library.json"])
            self.assertEqual(archive.read("documents/alpha.md").decode("utf-8"), "# Alpha\nThe first note.")
            self.assertEqual(archive.read("documents/notes/beta.md").decode("utf-8"), "Beta plain text.")
            exported = json.loads(archive.read("library.json").decode("utf-8"))
        self.assertEqual(exported, json.loads((self.config.data_dir / "library.json").read_text(encoding="utf-8")))
        self.assertEqual(len(exported["documents"]), 2)

    def test_zip_keeps_unicode_text(self):
        self.write("café.md", "# Café\nnaïve résumé")
        self.ingest()
        with self.download() as archive:
            self.assertEqual(archive.read("documents/café.md").decode("utf-8"), "# Café\nnaïve résumé")

    def test_md_and_txt_with_the_same_name_both_go_in_the_zip(self):
        self.write("same.md", "markdown")
        self.write("same.txt", "plain")
        self.ingest()
        with self.download() as archive:
            documents = [name for name in archive.namelist() if name.startswith("documents/")]
            self.assertEqual(len(documents), 2)
            self.assertTrue(all(name.endswith(".md") for name in documents))
            self.assertEqual(sorted(archive.read(name).decode("utf-8") for name in documents), ["markdown", "plain"])

    def test_empty_library_gives_a_zip_with_library_json(self):
        with self.download() as archive:
            self.assertEqual(archive.namelist(), ["library.json"])
            self.assertEqual(json.loads(archive.read("library.json")), {"documents": []})

    def test_removed_document_is_not_in_the_zip(self):
        self.write("a.md", "apple")
        self.write("b.md", "banana")
        self.ingest()
        library.remove(self.config.data_dir, library.document_id("a.md"))
        with self.download() as archive:
            self.assertNotIn("documents/a.md", archive.namelist())
            self.assertIn("documents/b.md", archive.namelist())

    def test_missing_file_is_left_out_and_the_download_still_works(self):
        self.write("keep.md", "kept")
        self.write("gone.md", "lost")
        self.ingest()
        (self.config.library_dir / "gone.md").unlink()
        with self.download() as archive:
            self.assertIn("documents/keep.md", archive.namelist())
            self.assertNotIn("documents/gone.md", archive.namelist())

    def test_path_outside_the_library_folder_is_not_read(self):
        (Path(self.tmp.name) / "secret.md").write_text("topsecret", encoding="utf-8")
        library.add(self.config.data_dir, {"id": "bad", "title": "Bad", "path": "../secret.md", "passages": []})
        archive_bytes, missing = export.build_zip(self.config.library_dir, self.config.data_dir)
        self.assertEqual(missing, ["../secret.md"])
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as archive:
            self.assertEqual(archive.namelist(), ["library.json"])
            for name in archive.namelist():
                self.assertNotIn("..", name)


class ArchiveNameTest(unittest.TestCase):
    def test_txt_becomes_md_under_documents(self):
        self.assertEqual(export.archive_name("notes/a.txt", "id1", set()), "documents/notes/a.md")

    def test_name_in_use_gets_the_document_id(self):
        self.assertEqual(export.archive_name("a.txt", "abc123", {"documents/a.md"}), "documents/a-abc123.md")


if __name__ == "__main__":
    unittest.main()
