import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library


class LibraryTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        path = self.config.library_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def ingest(self):
        return library.ingest_folder(self.config.data_dir, self.config.library_dir)

    def test_ingest_reads_markdown_and_text_files_in_subfolders(self):
        self.write("a.md", "# Alpha\nSome words.")
        self.write("notes/b.txt", "Plain text.")
        self.write("image.png", "not a document")
        self.assertEqual(self.ingest(), 2)
        self.assertEqual(len(library.list_all(self.config.data_dir)), 2)

    def test_title_is_the_first_heading(self):
        self.write("a.md", "Intro line\n## Second level heading\nText.")
        self.ingest()
        self.assertEqual(library.list_all(self.config.data_dir)[0]["title"], "Second level heading")

    def test_title_is_the_file_name_when_there_is_no_heading(self):
        self.write("my-notes.txt", "No heading here.")
        self.ingest()
        self.assertEqual(library.list_all(self.config.data_dir)[0]["title"], "my-notes")

    def test_document_has_its_path_and_passages(self):
        self.write("notes/b.md", "# B\n" + " ".join(["word"] * 150))
        self.ingest()
        document = library.list_all(self.config.data_dir)[0]
        self.assertEqual(document["path"], "notes/b.md")
        self.assertEqual(len(document["passages"]), 3)
        self.assertIn("text", document["passages"][0])

    def test_ingest_two_times_gives_no_duplicates(self):
        self.write("a.md", "# Alpha\nWords.")
        self.ingest()
        self.ingest()
        self.assertEqual(len(library.list_all(self.config.data_dir)), 1)

    def test_get_and_remove_a_document(self):
        self.write("a.md", "# Alpha\nWords.")
        self.ingest()
        doc_id = library.list_all(self.config.data_dir)[0]["id"]
        self.assertEqual(library.get(self.config.data_dir, doc_id)["title"], "Alpha")
        self.assertTrue(library.remove(self.config.data_dir, doc_id))
        self.assertIsNone(library.get(self.config.data_dir, doc_id))
        self.assertFalse(library.remove(self.config.data_dir, doc_id))

    def test_add_a_document_from_text(self):
        document = library.make_document("web/page.html", "A web page", "Text from the web.")
        library.add(self.config.data_dir, document)
        self.assertEqual(library.get(self.config.data_dir, document["id"])["title"], "A web page")

    def test_passages_have_citation_fields(self):
        """Card C04 citations."""
        self.write("a.md", "# Alpha\nWords about agents.")
        self.ingest()
        passage = library.list_all(self.config.data_dir)[0]["passages"][0]
        self.assertEqual((passage["section"], passage["line"]), ("Alpha", 1))

    def test_old_library_without_citations_is_ingested_again(self):
        """Card C04 citations."""
        self.write("a.md", "# Alpha\nWords.")
        old = {"id": "old", "title": "Alpha", "path": "a.md", "passages": [{"id": "old-0", "text": "Words."}]}
        library.add(self.config.data_dir, old)
        self.assertTrue(library.upgrade(self.config.data_dir, self.config.library_dir))
        passages = [p for d in library.list_all(self.config.data_dir) for p in d["passages"]]
        self.assertTrue(all("line" in p for p in passages))
        self.assertFalse(library.upgrade(self.config.data_dir, self.config.library_dir))

    def test_citation_text(self):
        """Card C04 citations."""
        self.assertEqual(library.citation("Alpha", "Setup", 4), "Alpha > Setup, line 4")
        self.assertEqual(library.citation("Alpha", "", 1), "Alpha, line 1")

    def test_ingest_page_ingests_the_library(self):
        self.write("a.md", "# Alpha\nWords.")
        app = App()
        response = app.dispatch(Request(method="POST", path="/ingest", config=self.config))
        self.assertIn("1 documents", response.body)
        home = app.dispatch(Request(path="/", config=self.config))
        self.assertIn("1 documents", home.body)
        self.assertIn('action="/ingest"', home.body)


if __name__ == "__main__":
    unittest.main()
