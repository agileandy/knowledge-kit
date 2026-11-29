"""Card C07 notebook. The tests use the fake agent."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store


class NotebookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library", agent_timeout=10)
        document = library.make_document("a.md", "Guide", "# Harness\nThe harness runs agents.")
        library.add(self.config.data_dir, document)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def request(self, method="GET", **values):
        form = values if method == "POST" else {}
        query = values if method == "GET" else {}
        return self.app.dispatch(Request(method=method, path="/notebook", form=form, query=query, config=self.config))

    def save(self, question, reply):
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": reply}):
            return self.request("POST", action="ask", question=question)

    def entries(self):
        return store.load(self.config.data_dir, "notebook", {"entries": []})["entries"]

    def test_saves_the_question_answer_citations_and_date(self):
        self.save("What does the harness do?", "It runs agents [1].")
        entry = self.entries()[0]
        self.assertEqual(entry["question"], "What does the harness do?")
        self.assertEqual(entry["answer"], "It runs agents [1].")
        self.assertEqual(entry["citations"][0]["citation"], "Guide > Harness, line 1")
        self.assertRegex(entry["date"], r"^\d{4}-\d{2}-\d{2}")

    def test_lists_the_newest_entry_first(self):
        self.save("First harness question", "One [1].")
        self.save("Second harness question", "Two [1].")
        body = self.request().body
        self.assertLess(body.index("Second harness question"), body.index("First harness question"))

    def test_deletes_an_entry(self):
        self.save("What does the harness do?", "It runs agents [1].")
        self.request("POST", action="delete", id=self.entries()[0]["id"])
        self.assertEqual(self.entries(), [])

    def test_exports_the_notebook_as_markdown(self):
        self.save("What does the harness do?", "It runs agents [1].")
        response = self.request(export="1")
        self.assertTrue(response.content_type.startswith("text/markdown"))
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertIn("## What does the harness do?", response.body)
        self.assertIn("- [1] Guide > Harness, line 1", response.body)

    def test_agent_error_saves_nothing(self):
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "1"}):
            body = self.request("POST", action="ask", question="harness").body
        self.assertIn("The agent failed", body)
        self.assertEqual(self.entries(), [])


if __name__ == "__main__":
    unittest.main()
