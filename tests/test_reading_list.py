"""Card C16 reading-list: track which documents a user has read. See BACKLOG.md."""

import json
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, reading_list


class ReadingListTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "alpha.md").write_text("# Alpha <b>bold</b>\nText.", encoding="utf-8")
        (self.config.library_dir / "beta.md").write_text("# Beta\nText.", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.alpha = library.document_id("alpha.md")
        self.beta = library.document_id("beta.md")
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        return self.app.dispatch(Request(path="/reading-list", config=self.config))

    def post(self, **form):
        return self.app.dispatch(Request(method="POST", path="/reading-list", form=form, config=self.config))

    def section(self, body, heading):
        """The part of the page under one status heading."""
        part = body.split(f"<h2>{heading}</h2>", 1)[1]
        return part.split("<h2>", 1)[0]

    def test_reading_list_is_in_the_menu(self):
        self.assertIn(("/reading-list", "Reading list"), self.app.menu)

    def test_default_status_is_to_read(self):
        self.assertEqual(reading_list.status(self.config.data_dir, self.alpha), "to read")

    def test_set_status_is_saved_in_the_data_file(self):
        reading_list.set_status(self.config.data_dir, self.alpha, "done")
        data = json.loads((self.config.data_dir / "reading-list.json").read_text(encoding="utf-8"))
        self.assertEqual(data[self.alpha], "done")
        self.assertEqual(reading_list.status(self.config.data_dir, self.alpha), "done")

    def test_unknown_status_is_refused(self):
        with self.assertRaises(ValueError):
            reading_list.set_status(self.config.data_dir, self.alpha, "skimmed")

    def test_page_groups_documents_by_status(self):
        reading_list.set_status(self.config.data_dir, self.beta, "reading")
        body = self.get().body
        self.assertIn("Alpha", self.section(body, "To read"))
        self.assertIn("Beta", self.section(body, "Reading"))
        self.assertNotIn("Beta", self.section(body, "To read"))
        self.assertIn("Nothing here", self.section(body, "Done"))

    def test_page_escapes_the_title(self):
        body = self.get().body
        self.assertIn("Alpha &lt;b&gt;bold&lt;/b&gt;", body)
        self.assertNotIn("<b>bold</b>", body)

    def test_post_changes_the_status(self):
        response = self.post(id=self.alpha, status="done")
        self.assertEqual(response.status, 200)
        self.assertEqual(reading_list.status(self.config.data_dir, self.alpha), "done")
        self.assertIn("Alpha", self.section(response.body, "Done"))

    def test_post_with_unknown_status_shows_an_error(self):
        response = self.post(id=self.alpha, status="skimmed")
        self.assertIn('class="error"', response.body)
        self.assertEqual(reading_list.status(self.config.data_dir, self.alpha), "to read")

    def test_post_with_unknown_document_shows_an_error(self):
        response = self.post(id="nope", status="done")
        self.assertIn('class="error"', response.body)
        self.assertFalse((self.config.data_dir / "reading-list.json").exists())

    def test_removed_document_is_hidden_and_its_status_comes_back(self):
        reading_list.set_status(self.config.data_dir, self.alpha, "done")
        library.remove(self.config.data_dir, self.alpha)
        self.assertNotIn("Alpha", self.get().body.split("</nav>", 1)[1])
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.assertIn("Alpha", self.section(self.get().body, "Done"))

    def test_empty_library_shows_a_message(self):
        library.remove(self.config.data_dir, self.alpha)
        library.remove(self.config.data_dir, self.beta)
        self.assertIn("The library is empty", self.get().body)


if __name__ == "__main__":
    unittest.main()
