"""Card C25 health: the Health page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import health


class HealthTest(unittest.TestCase):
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
        return path

    def ingest(self):
        library.ingest(self.config.library_dir, self.config.data_dir)

    def check(self):
        return health.check(library.list_all(self.config.data_dir), self.config.library_dir)

    def get(self):
        return self.app.dispatch(Request(path="/health", config=self.config))

    def body(self):
        return self.get().body.split("</nav>", 1)[1]

    # --- check() ---

    def test_healthy_library_has_no_problems(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        result = self.check()
        self.assertEqual(result, {"not_ingested": [], "missing": [], "changed": [], "no_passages": []})

    def test_file_not_in_the_library(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        self.write("notes/new.txt", "new text")
        self.write("image.png", "not a document")
        self.assertEqual(self.check()["not_ingested"], ["notes/new.txt"])

    def test_removed_document_file_is_not_in_the_library(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        library.remove(self.config.data_dir, library.document_id("a.md"))
        self.assertEqual(self.check()["not_ingested"], ["a.md"])

    def test_document_whose_file_is_missing(self):
        self.write("a.md", "# Apple\ntext")
        self.write("b.md", "# Banana\ntext")
        self.ingest()
        (self.config.library_dir / "b.md").unlink()
        result = self.check()
        self.assertEqual([doc["title"] for doc in result["missing"]], ["Banana"])
        self.assertEqual(result["not_ingested"], [])
        self.assertEqual(result["changed"], [])

    def test_path_outside_the_library_folder_is_missing(self):
        (Path(self.tmp.name) / "secret.md").write_text("# Secret\ntext", encoding="utf-8")
        library.add(self.config.data_dir, {"id": "bad", "title": "Bad", "path": "../secret.md", "passages": ["x"]})
        result = self.check()
        self.assertEqual([doc["title"] for doc in result["missing"]], ["Bad"])

    def test_document_whose_file_changed_after_the_ingest(self):
        self.write("a.md", "# Apple\ntext")
        self.write("b.md", "# Banana\ntext")
        self.ingest()
        self.write("b.md", "# Banana\nnew text after the ingest")
        self.assertEqual([doc["title"] for doc in self.check()["changed"]], ["Banana"])

    def test_title_change_is_a_change(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        self.write("a.md", "# Green apple\ntext")
        self.assertEqual([doc["path"] for doc in self.check()["changed"]], ["a.md"])

    def test_ingest_again_clears_the_change(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        self.write("a.md", "# Apple\nnew text")
        self.ingest()
        self.assertEqual(self.check()["changed"], [])

    def test_document_with_no_passages(self):
        self.write("a.md", "# Apple\ntext")
        self.write("empty.md", "")
        self.ingest()
        result = self.check()
        self.assertEqual([doc["path"] for doc in result["no_passages"]], ["empty.md"])
        self.assertEqual(result["changed"], [])

    def test_document_with_no_passages_field_has_no_passages(self):
        self.write("a.md", "# Apple\ntext")
        library.add(self.config.data_dir, {"id": library.document_id("a.md"), "title": "Apple", "path": "a.md"})
        self.assertEqual([doc["title"] for doc in self.check()["no_passages"]], ["Apple"])

    def test_missing_library_folder_does_not_stop_the_check(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        (self.config.library_dir / "a.md").unlink()
        self.config.library_dir.rmdir()
        result = self.check()
        self.assertEqual(result["not_ingested"], [])
        self.assertEqual([doc["title"] for doc in result["missing"]], ["Apple"])

    # --- the page ---

    def test_health_is_in_the_menu(self):
        self.assertIn(("/health", "Health"), self.app.menu)

    def test_page_lists_each_problem_with_a_count(self):
        self.write("ok.md", "# Fine\ntext")
        self.write("gone.md", "# Gone\ntext")
        self.write("edit.md", "# Edited\ntext")
        self.write("empty.md", "")
        self.ingest()
        (self.config.library_dir / "gone.md").unlink()
        self.write("edit.md", "# Edited\nmore text")
        self.write("new1.md", "# New one\ntext")
        self.write("new2.md", "# New two\ntext")

        response = self.get()
        self.assertEqual(response.status, 200)
        body = response.body.split("</nav>", 1)[1]
        self.assertIn("Files not in the library (2)", body)
        self.assertIn("new1.md", body)
        self.assertIn("new2.md", body)
        self.assertIn("Documents whose file is missing (1)", body)
        self.assertIn("Gone", body)
        self.assertIn("Documents whose file changed after the last ingest (1)", body)
        self.assertIn("Edited", body)
        self.assertIn("Documents with no passages (1)", body)
        self.assertIn("empty.md", body)
        self.assertNotIn("Fine", body)

    def test_healthy_library_shows_zero_counts_and_a_message(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        body = self.body()
        self.assertIn("Files not in the library (0)", body)
        self.assertIn("Documents whose file is missing (0)", body)
        self.assertIn("Documents whose file changed after the last ingest (0)", body)
        self.assertIn("Documents with no passages (0)", body)
        self.assertIn("No problems", body)

    def test_empty_library_lists_files_to_ingest(self):
        self.write("a.md", "# Apple\ntext")
        body = self.body()
        self.assertIn("Files not in the library (1)", body)
        self.assertIn("a.md", body)

    def test_page_escapes_titles_and_paths(self):
        self.write("x<y>.md", "# Bad <script>x</script>\ntext")
        self.ingest()
        (self.config.library_dir / "x<y>.md").unlink()
        self.write("n<b>.md", "text")
        body = self.body()
        self.assertNotIn("<script>", body)
        self.assertNotIn("<b>", body)
        self.assertIn("Bad &lt;script&gt;", body)
        self.assertIn("x&lt;y&gt;.md", body)
        self.assertIn("n&lt;b&gt;.md", body)

    def test_unreadable_file_does_not_stop_the_page(self):
        self.write("a.md", "# Apple\ntext")
        self.ingest()
        path = self.config.library_dir / "a.md"
        path.unlink()
        path.mkdir()  # The path exists but is not a file.
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("Documents whose file is missing (1)", response.body)


if __name__ == "__main__":
    unittest.main()
