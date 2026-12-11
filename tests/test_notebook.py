"""Card C07 notebook. See BACKLOG.md."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library, notebook, store
from kit.features import notebook as notebook_page


def doc(doc_id, title, passages, sections=None):
    citations = [
        {"doc_id": doc_id, "section": (sections or {}).get(index, ""), "line": index * 10 + 1}
        for index in range(len(passages))
    ]
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages, "citations": citations}


class NotebookTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.log = root / "prompt.txt"
        self.env = mock.patch.dict(os.environ, {"KIT_FAKE_LOG": str(self.log)})
        self.env.start()
        for name in ("KIT_FAKE_REPLY", "KIT_FAKE_REPLY_FILE", "KIT_FAKE_EXIT", "KIT_FAKE_SLEEP"):
            os.environ.pop(name, None)
        library.add_many(
            self.config.data_dir,
            [doc("a", "Apples", ["apples are red", "pears are green"], sections={0: "Colour"})],
        )

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def dispatch(self, method="GET", query=None, form=None):
        app = App(features=[notebook_page])
        request = Request(method=method, path="/notebook", query=query or {}, form=form or {}, config=self.config)
        return app.dispatch(request)

    def ask(self, question, reply="Apples are red [1]."):
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": reply}):
            return self.dispatch("POST", form={"action": "ask", "q": question})

    def saved(self):
        return store.load(self.config.data_dir, "notebook", {"entries": []})["entries"]


class AskAndSaveTest(NotebookTestCase):
    def test_page_has_a_question_field(self):
        response = self.dispatch()
        self.assertEqual(response.status, 200)
        self.assertIn('name="q"', response.body)

    def test_ask_saves_question_answer_citations_and_date(self):
        self.ask("What colour are apples?")
        entries = self.saved()
        self.assertEqual(len(entries), 1)
        entry = entries[0]
        self.assertEqual(entry["question"], "What colour are apples?")
        self.assertEqual(entry["answer"], "Apples are red [1].")
        self.assertEqual(entry["citations"][0]["number"], 1)
        self.assertEqual(entry["citations"][0]["citation"], "Apples > Colour, line 1")
        self.assertEqual(entry["citations"][0]["passage"], "apples are red")
        self.assertRegex(entry["date"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

    def test_only_cited_passages_are_saved(self):
        self.ask("apples", reply="No citation here.")
        self.assertEqual(self.saved()[0]["citations"], [])

    def test_ask_uses_the_c05_function(self):
        with mock.patch.object(notebook, "ask", wraps=notebook.ask) as ask:
            self.ask("apples")
        ask.assert_called_once()

    def test_page_shows_the_answer_and_citation(self):
        body = self.ask("apples").body
        self.assertIn("Apples are red [1].", body)
        self.assertIn("Apples &gt; Colour, line 1", body)

    def test_agent_failure_shows_an_error_and_saves_nothing(self):
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"}):
            response = self.dispatch("POST", form={"action": "ask", "q": "apples"})
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertEqual(self.saved(), [])

    def test_no_match_shows_a_message_and_saves_nothing(self):
        body = self.dispatch("POST", form={"action": "ask", "q": "zebras"}).body
        self.assertIn("Nothing in your library matches this question", body)
        self.assertEqual(self.saved(), [])

    def test_empty_question_saves_nothing(self):
        self.dispatch("POST", form={"action": "ask", "q": "   "})
        self.assertEqual(self.saved(), [])

    def test_page_escapes_question_and_answer(self):
        body = self.ask("apples <i>x</i>", reply="<b>bold</b> [1]").body
        self.assertNotIn("<b>bold", body)
        self.assertNotIn("<i>x", body)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", body)


class ListAndDeleteTest(NotebookTestCase):
    def test_entries_are_listed_newest_first(self):
        self.ask("first apples")
        self.ask("second apples")
        body = self.dispatch().body
        self.assertLess(body.index("second apples"), body.index("first apples"))

    def test_delete_removes_one_entry(self):
        self.ask("first apples")
        self.ask("second apples")
        first = next(e for e in self.saved() if e["question"] == "first apples")
        body = self.dispatch("POST", form={"action": "delete", "id": str(first["id"])}).body
        self.assertEqual([e["question"] for e in self.saved()], ["second apples"])
        self.assertNotIn("first apples", body)

    def test_delete_of_unknown_id_changes_nothing(self):
        self.ask("apples")
        response = self.dispatch("POST", form={"action": "delete", "id": "999"})
        self.assertEqual(response.status, 200)
        self.assertEqual(len(self.saved()), 1)

    def test_ids_are_not_used_again_after_a_delete(self):
        self.ask("one apples")
        self.ask("two apples")
        last = max(e["id"] for e in self.saved())
        self.dispatch("POST", form={"action": "delete", "id": str(last)})
        self.ask("three apples")
        self.assertEqual(len({e["id"] for e in self.saved()}), 2)
        self.assertGreater(max(e["id"] for e in self.saved()), last)


class ExportTest(NotebookTestCase):
    def test_export_downloads_one_markdown_file_with_citations_under_each_answer(self):
        self.ask("first apples", reply="Apples are red [1].")
        self.ask("second apples pears", reply="Pears are green [2].")
        response = self.dispatch(query={"export": "1"})
        self.assertEqual(response.status, 200)
        self.assertTrue(response.content_type.startswith("text/markdown"))
        self.assertIn("attachment", response.headers["Content-Disposition"])
        self.assertIn(".md", response.headers["Content-Disposition"])
        text = response.body
        self.assertIn("## second apples pears", text)
        self.assertLess(text.index("second apples"), text.index("first apples"))
        first = text[text.index("## first apples"):]
        self.assertLess(first.index("Apples are red [1]."), first.index("[1] Apples > Colour, line 1"))
        second = text[text.index("## second apples"):text.index("## first apples")]
        self.assertLess(second.index("Pears are green [2]."), second.index("] Apples"))
        self.assertIn("[2] Apples", second)

    def test_export_of_an_empty_notebook(self):
        response = self.dispatch(query={"export": "1"})
        self.assertIn("# Notebook", response.body)

    def test_page_has_an_export_link(self):
        self.assertIn('href="/notebook?export=1"', self.dispatch().body)


if __name__ == "__main__":
    unittest.main()
