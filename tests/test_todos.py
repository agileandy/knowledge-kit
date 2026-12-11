"""Card C45 todos: the open tasks in the library. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import todos

PLAN = """# Launch plan
- [ ] Write the <b>draft</b>
- [x] Book the room
- [X] Send the invite
Some text. TODO: call Sam
  - [ ] Nested task
- [x] Done item with TODO: in it
Not a task - [ ] in the middle
"""

DONE = """# Finished chores
- [x] Everything is done
"""


class OpenTasksTest(unittest.TestCase):
    def test_open_tasks_in_order(self):
        self.assertEqual(
            todos.open_tasks(PLAN),
            [
                "- [ ] Write the <b>draft</b>",
                "Some text. TODO: call Sam",
                "- [ ] Nested task",
            ],
        )

    def test_done_tasks_are_not_open(self):
        self.assertEqual(todos.open_tasks(DONE), [])

    def test_text_with_no_tasks_gives_an_empty_list(self):
        self.assertEqual(todos.open_tasks("plain text\nmore text"), [])


class TodosPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "plan.md").write_text(PLAN, encoding="utf-8")
        (self.config.library_dir / "done.md").write_text(DONE, encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        return self.app.dispatch(Request(path="/todos", query={}, config=self.config))

    def doc(self, path):
        return library.get(self.config.data_dir, library.document_id(path))

    def test_todos_is_in_the_menu(self):
        self.assertIn(("/todos", "Todos"), self.app.menu)

    def test_page_lists_open_tasks_grouped_by_title(self):
        body = self.get().body
        self.assertIn(self.doc("plan.md")["title"], body)
        self.assertIn("TODO: call Sam", body)
        self.assertIn("Nested task", body)

    def test_page_does_not_show_done_tasks(self):
        body = self.get().body
        self.assertNotIn("Book the room", body)
        self.assertNotIn("Send the invite", body)
        self.assertNotIn("Done item with TODO", body)

    def test_each_group_shows_its_open_task_count(self):
        self.assertIn('class="count">3<', self.get().body)

    def test_document_with_no_open_tasks_is_not_on_the_page(self):
        self.assertNotIn(self.doc("done.md")["title"], self.get().body)

    def test_tasks_are_escaped(self):
        body = self.get().body
        self.assertIn("Write the &lt;b&gt;draft&lt;/b&gt;", body)
        self.assertNotIn("<b>draft</b>", body)

    def test_library_with_no_open_tasks_shows_no_open_tasks(self):
        library.remove(self.config.data_dir, library.document_id("plan.md"))
        self.assertIn("No open tasks", self.get().body)

    def test_empty_library_shows_no_open_tasks(self):
        library.remove(self.config.data_dir, library.document_id("plan.md"))
        library.remove(self.config.data_dir, library.document_id("done.md"))
        self.assertIn("No open tasks", self.get().body)

    def test_missing_file_shows_an_error_message(self):
        (self.config.library_dir / "plan.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)


if __name__ == "__main__":
    unittest.main()
