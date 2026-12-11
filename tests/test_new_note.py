"""Card C13 new-note. See BACKLOG.md. The tests use a temporary folder."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import new_note


class SlugTest(unittest.TestCase):
    def test_lower_case_and_hyphens(self):
        self.assertEqual(new_note.slugify("My First Note!"), "my-first-note")

    def test_no_leading_or_trailing_hyphens(self):
        self.assertEqual(new_note.slugify("  --Hello, World--  "), "hello-world")

    def test_title_with_no_letters_gives_note(self):
        self.assertEqual(new_note.slugify("!!!"), "note")

    def test_path_characters_are_removed(self):
        self.assertEqual(new_note.slugify("../../etc/passwd"), "etc-passwd")

    def test_long_title_is_cut(self):
        self.assertLessEqual(len(new_note.slugify("word " * 50)), 60)


class NewNoteTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.app = App([new_note])
        self.notes = self.config.library_dir / "notes"

    def tearDown(self):
        self.temp.cleanup()

    def post(self, title, text):
        form = {"title": title, "text": text}
        return self.app.dispatch(Request(method="POST", path="/new-note", form=form, config=self.config))

    def test_page_has_a_title_field_and_a_text_field(self):
        response = self.app.dispatch(Request(path="/new-note", config=self.config))
        self.assertEqual(response.status, 200)
        self.assertIn('name="title"', response.body)
        self.assertIn('<textarea name="text"', response.body)

    def test_menu_title_is_new_note(self):
        self.assertIn(("/new-note", "New note"), self.app.menu)

    def test_note_is_saved_as_a_markdown_file(self):
        self.post("My First Note", "Some text about RAG.")
        path = self.notes / "my-first-note.md"
        self.assertTrue(path.is_file())
        content = path.read_text(encoding="utf-8")
        self.assertTrue(content.startswith("# My First Note\n"))
        self.assertIn("Some text about RAG.", content)

    def test_note_is_in_the_library(self):
        response = self.post("My First Note", "Some text about RAG.")
        self.assertEqual(response.status, 200)
        [document] = library.list_all(self.config.data_dir)
        self.assertEqual(document["title"], "My First Note")
        self.assertEqual(document["path"], "notes/my-first-note.md")
        self.assertIn("Some text about RAG.", " ".join(document["passages"]))
        self.assertIn("citations", document)

    def test_same_title_adds_a_number_and_does_not_write_over_a_file(self):
        self.post("Idea", "First text.")
        self.post("Idea", "Second text.")
        self.post("Idea", "Third text.")
        self.assertIn("First text.", (self.notes / "idea.md").read_text(encoding="utf-8"))
        self.assertIn("Second text.", (self.notes / "idea-2.md").read_text(encoding="utf-8"))
        self.assertIn("Third text.", (self.notes / "idea-3.md").read_text(encoding="utf-8"))
        self.assertEqual(len(library.list_all(self.config.data_dir)), 3)

    def test_file_that_exists_on_the_disk_is_not_written_over(self):
        self.notes.mkdir(parents=True)
        (self.notes / "idea.md").write_text("Old text.", encoding="utf-8")
        self.post("Idea", "New text.")
        self.assertEqual((self.notes / "idea.md").read_text(encoding="utf-8"), "Old text.")
        self.assertIn("New text.", (self.notes / "idea-2.md").read_text(encoding="utf-8"))

    def test_note_survives_a_new_ingest_with_no_duplicate(self):
        self.post("Idea", "Text.")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.assertEqual(len(library.list_all(self.config.data_dir)), 1)

    def test_empty_title_shows_an_error(self):
        response = self.post("   ", "Some text.")
        self.assertIn('class="error"', response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])
        self.assertFalse(self.notes.exists())

    def test_empty_text_shows_an_error(self):
        response = self.post("Idea", "  \n ")
        self.assertIn('class="error"', response.body)
        self.assertEqual(library.list_all(self.config.data_dir), [])
        self.assertFalse(self.notes.exists())

    def test_error_keeps_what_the_user_typed(self):
        response = self.post("Keep me", "")
        self.assertIn('value="Keep me"', response.body)

    def test_title_and_text_are_escaped(self):
        response = self.post("<b>Bold</b>", "Text.")
        self.assertNotIn("<b>Bold</b>", response.body)
        self.assertIn("&lt;b&gt;Bold&lt;/b&gt;", response.body)

    def test_title_on_more_than_one_line_becomes_one_line(self):
        self.post("Line one\nLine two", "Text.")
        [document] = library.list_all(self.config.data_dir)
        self.assertEqual(document["title"], "Line one Line two")


if __name__ == "__main__":
    unittest.main()
