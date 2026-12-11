"""Card C41 recent: the Recent page. See BACKLOG.md."""

import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import recent

BASE = datetime(2026, 1, 1, 9, 0).timestamp()


class RecentPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text, mtime):
        path = self.config.library_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        os.utime(path, (mtime, mtime))

    def get(self):
        return self.app.dispatch(Request(path="/recent", config=self.config))

    def body(self):
        return self.get().body.split("</nav>", 1)[1]

    def test_recent_is_in_the_menu(self):
        self.assertIn(("/recent", "Recent"), self.app.menu)

    def test_empty_library_shows_a_message(self):
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("The library is empty", response.body)

    def test_lists_the_ten_newest_documents_newest_first(self):
        for i in range(12):
            self.write(f"doc{i:02}.md", f"# Doc {i:02}\ntext", BASE + i * 3600)
        library.ingest(self.config.library_dir, self.config.data_dir)
        body = self.body()
        self.assertNotIn("Doc 00", body)
        self.assertNotIn("Doc 01", body)
        self.assertEqual(body.count('<tr class="doc">'), 10)
        self.assertLess(body.index("Doc 11"), body.index("Doc 10"))
        self.assertLess(body.index("Doc 10"), body.index("Doc 02"))

    def test_row_shows_title_path_and_date_and_time(self):
        when = datetime(2026, 3, 4, 15, 30).timestamp()
        self.write("notes/plan.md", "# The plan\ntext", when)
        library.ingest(self.config.library_dir, self.config.data_dir)
        body = self.body()
        self.assertIn("The plan", body)
        self.assertIn("notes/plan.md", body)
        self.assertIn("2026-03-04 15:30", body)

    def test_missing_file_shows_file_not_found_and_the_page_still_works(self):
        self.write("keep.md", "# Keep\ntext", BASE)
        self.write("gone.md", "# Gone\ntext", BASE + 60)
        library.ingest(self.config.library_dir, self.config.data_dir)
        (self.config.library_dir / "gone.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        gone_row = response.body.split("Gone", 1)[1].split("</tr>", 1)[0]
        self.assertIn("File not found", gone_row)
        self.assertIn(datetime.fromtimestamp(BASE).strftime("%Y-%m-%d %H:%M"), response.body)

    def test_existing_files_come_before_missing_files(self):
        self.write("keep.md", "# Keep\ntext", BASE)
        self.write("gone.md", "# Gone\ntext", BASE + 60)
        library.ingest(self.config.library_dir, self.config.data_dir)
        (self.config.library_dir / "gone.md").unlink()
        body = self.body()
        self.assertLess(body.index("Keep"), body.index("Gone"))

    def test_path_outside_the_library_folder_is_not_found(self):
        (Path(self.tmp.name) / "secret.md").write_text("secret", encoding="utf-8")
        library.add(self.config.data_dir, {"id": "bad", "title": "Bad", "path": "../secret.md", "passages": []})
        body = self.body()
        self.assertIn("File not found", body)

    def test_page_escapes_titles_and_paths(self):
        self.write("x<y>.md", "# Bad <script>x</script>\ntext", BASE)
        library.ingest(self.config.library_dir, self.config.data_dir)
        body = self.body()
        self.assertNotIn("<script>", body)
        self.assertIn("Bad &lt;script&gt;", body)
        self.assertIn("x&lt;y&gt;.md", body)

    def test_newest_puts_missing_files_last(self):
        self.write("old.md", "old", BASE)
        self.write("new.md", "new", BASE + 60)
        documents = [{"title": t, "path": p} for t, p in [("Gone", "gone.md"), ("Old", "old.md"), ("New", "new.md")]]
        result = recent.newest(documents, self.config.library_dir)
        self.assertEqual([doc["title"] for doc, _ in result], ["New", "Old", "Gone"])
        self.assertIsNone(result[2][1])

    def test_removed_document_is_not_shown(self):
        self.write("a.md", "# Apple\ntext", BASE)
        self.write("b.md", "# Banana\ntext", BASE)
        library.ingest(self.config.library_dir, self.config.data_dir)
        library.remove(self.config.data_dir, library.document_id("a.md"))
        body = self.body()
        self.assertNotIn("Apple", body)
        self.assertIn("Banana", body)


if __name__ == "__main__":
    unittest.main()
