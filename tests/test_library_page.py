"""Card C08 library: the Library page. See BACKLOG.md."""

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
        (self.config.library_dir / "zebra.md").write_text("# Zebra\nstripes " * 3, encoding="utf-8")
        (self.config.library_dir / "sub").mkdir()
        (self.config.library_dir / "sub" / "apple.md").write_text(
            "# Apple <b>pie</b>\nA red <i>fruit</i>.\nSecond line.", encoding="utf-8"
        )
        (self.config.library_dir / "mango.txt").write_text("mango " * 150, encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def doc_id(self, path):
        return library.document_id(path)

    def get(self, **query):
        return self.app.dispatch(Request(path="/library", query=query, config=self.config))

    def post(self, **form):
        return self.app.dispatch(Request(method="POST", path="/library", form=form, config=self.config))

    def test_library_is_in_the_menu(self):
        self.assertIn(("/library", "Library"), self.app.menu)

    def test_list_shows_title_path_and_passage_count_sorted_by_title(self):
        body = self.get().body.split("</nav>", 1)[1]
        self.assertIn("sub/apple.md", body)
        self.assertIn("mango.txt", body)
        self.assertIn("zebra.md", body)
        mango = library.get(self.config.data_dir, self.doc_id("mango.txt"))
        self.assertIn(f"{len(mango['passages'])} passages", body)
        apple, mango_at, zebra = (body.index(t) for t in ("Apple", "mango", "Zebra"))
        self.assertLess(apple, mango_at)
        self.assertLess(mango_at, zebra)

    def test_list_escapes_the_title(self):
        body = self.get().body
        self.assertIn("Apple &lt;b&gt;pie&lt;/b&gt;", body)
        self.assertNotIn("<b>pie</b>", body)

    def test_each_title_links_to_the_document_page(self):
        self.assertIn(f'href="/library?id={self.doc_id("sub/apple.md")}"', self.get().body)

    def test_empty_library_shows_a_message(self):
        library.remove(self.config.data_dir, self.doc_id("zebra.md"))
        library.remove(self.config.data_dir, self.doc_id("mango.txt"))
        library.remove(self.config.data_dir, self.doc_id("sub/apple.md"))
        self.assertIn("The library is empty", self.get().body)

    def test_document_page_shows_the_full_text_escaped(self):
        response = self.get(id=self.doc_id("sub/apple.md"))
        self.assertEqual(response.status, 200)
        self.assertIn("A red &lt;i&gt;fruit&lt;/i&gt;.\nSecond line.", response.body)
        self.assertNotIn("<i>fruit</i>", response.body)

    def test_unknown_document_shows_not_found(self):
        response = self.get(id="nope")
        self.assertEqual(response.status, 404)
        self.assertIn("Document not found", response.body)

    def test_missing_file_shows_an_error_message(self):
        (self.config.library_dir / "zebra.md").unlink()
        response = self.get(id=self.doc_id("zebra.md"))
        self.assertIn('class="error"', response.body)
        self.assertIn("File not found", response.body)

    def test_path_outside_the_library_folder_is_not_read(self):
        secret = Path(self.tmp.name) / "secret.md"
        secret.write_text("TOP SECRET", encoding="utf-8")
        library.add(self.config.data_dir, {"id": "bad", "title": "Bad", "path": "../secret.md", "passages": []})
        body = self.get(id="bad").body
        self.assertNotIn("TOP SECRET", body)
        self.assertIn('class="error"', body)

    def test_remove_asks_the_user_to_confirm_first(self):
        doc_id = self.doc_id("zebra.md")
        body = self.get(remove=doc_id).body
        self.assertIn('method="post"', body)
        self.assertIn(f'value="{doc_id}"', body)
        self.assertIsNotNone(library.get(self.config.data_dir, doc_id))

    def test_post_without_confirm_does_not_remove(self):
        doc_id = self.doc_id("zebra.md")
        self.post(remove=doc_id)
        self.assertIsNotNone(library.get(self.config.data_dir, doc_id))

    def test_confirmed_remove_removes_the_document_but_not_the_file(self):
        doc_id = self.doc_id("zebra.md")
        response = self.post(remove=doc_id, confirm="yes")
        self.assertEqual(response.status, 200)
        self.assertIsNone(library.get(self.config.data_dir, doc_id))
        self.assertTrue((self.config.library_dir / "zebra.md").is_file())
        self.assertIn("Removed", response.body)
        self.assertNotIn("zebra.md", response.body.split("Removed", 1)[1])

    def test_remove_of_unknown_document_shows_a_message(self):
        response = self.post(remove="nope", confirm="yes")
        self.assertIn("Document not found", response.body)
        self.assertEqual(len(library.list_all(self.config.data_dir)), 3)


if __name__ == "__main__":
    unittest.main()
