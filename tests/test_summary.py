"""Card C19 summary. See BACKLOG.md."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store
from kit.core import summary as core
from kit.core.agent import AgentError
from kit.features import summary as summary_page


def doc(doc_id, title, passages):
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages, "citations": []}


class SummaryTestCase(unittest.TestCase):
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
            [
                doc("long", "Long <doc>", [f"passage number {n:02d}" for n in range(25)]),
                doc("short", "Short", ["only one passage"]),
            ],
        )
        self.app = App(features=[summary_page])

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def reply(self, text):
        return mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": text})

    def failing(self):
        return mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"})

    def get(self, doc_id=None):
        query = {"id": doc_id} if doc_id else {}
        return self.app.dispatch(Request(method="GET", path="/summary", query=query, config=self.config))

    def refresh(self, doc_id):
        form = {"id": doc_id, "action": "refresh"}
        return self.app.dispatch(Request(method="POST", path="/summary", form=form, config=self.config))

    def saved(self):
        return store.load(self.config.data_dir, "summary", {})


class PromptTest(SummaryTestCase):
    def test_prompt_uses_only_the_first_20_passages(self):
        prompt = core.build_prompt(library.get(self.config.data_dir, "long"))
        self.assertEqual(core.MAX_PASSAGES, 20)
        self.assertIn("passage number 00", prompt)
        self.assertIn("passage number 19", prompt)
        self.assertNotIn("passage number 20", prompt)
        self.assertNotIn("passage number 24", prompt)

    def test_prompt_asks_for_150_words_or_less(self):
        prompt = core.build_prompt(library.get(self.config.data_dir, "short"))
        self.assertIn("150 words", prompt)
        self.assertIn("only one passage", prompt)

    def test_the_agent_gets_the_prompt(self):
        core.summarize(self.config, library.get(self.config.data_dir, "long"))
        sent = self.log.read_text(encoding="utf-8")
        self.assertIn("passage number 19", sent)
        self.assertNotIn("passage number 20", sent)


class WordLimitTest(unittest.TestCase):
    def test_a_long_reply_is_cut_to_150_words(self):
        self.assertEqual(len(core.limit_words(" ".join(["word"] * 200)).split()), 150)

    def test_a_short_reply_does_not_change(self):
        self.assertEqual(core.limit_words("A short summary."), "A short summary.")


class StoreTest(SummaryTestCase):
    def test_summary_is_kept_in_data_summary_json(self):
        with self.reply("The summary."):
            core.summarize(self.config, library.get(self.config.data_dir, "short"))
        self.assertTrue((self.config.data_dir / "summary.json").is_file())
        self.assertEqual(core.get(self.config.data_dir, "short"), "The summary.")

    def test_agent_failure_raises_and_keeps_the_old_summary(self):
        document = library.get(self.config.data_dir, "short")
        with self.reply("Old summary."):
            core.summarize(self.config, document)
        with self.failing(), self.assertRaises(AgentError):
            core.summarize(self.config, document)
        self.assertEqual(core.get(self.config.data_dir, "short"), "Old summary.")


class SummaryPageTest(SummaryTestCase):
    def test_summary_is_in_the_menu(self):
        self.assertIn(("/summary", "Summary"), self.app.menu)

    def test_list_page_links_to_each_document(self):
        body = self.get().body
        self.assertIn("/summary?id=long", body)
        self.assertIn("/summary?id=short", body)
        self.assertIn("Long &lt;doc&gt;", body)
        self.assertFalse(self.log.exists())

    def test_document_page_gets_a_summary_from_the_agent(self):
        with self.reply("A short summary of the long document."):
            response = self.get("long")
        self.assertEqual(response.status, 200)
        self.assertIn("A short summary of the long document.", response.body)
        self.assertEqual(core.get(self.config.data_dir, "long"), "A short summary of the long document.")

    def test_page_shows_the_kept_summary_and_does_not_run_the_agent_again(self):
        with self.reply("First summary."):
            self.get("long")
        self.log.unlink()
        with self.reply("Second summary."):
            body = self.get("long").body
        self.assertIn("First summary.", body)
        self.assertFalse(self.log.exists())

    def test_page_has_a_refresh_button(self):
        with self.reply("First summary."):
            body = self.get("long").body
        self.assertIn('method="post"', body)
        self.assertIn("Refresh", body)

    def test_refresh_gets_a_new_summary(self):
        with self.reply("First summary."):
            self.get("long")
        with self.reply("Second summary."):
            body = self.refresh("long").body
        self.assertIn("Second summary.", body)
        self.assertNotIn("First summary.", body)
        self.assertEqual(core.get(self.config.data_dir, "long"), "Second summary.")

    def test_agent_failure_shows_an_error_and_keeps_the_old_summary(self):
        with self.reply("Old summary."):
            self.get("long")
        with self.failing():
            response = self.refresh("long")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("Old summary.", response.body)
        self.assertEqual(core.get(self.config.data_dir, "long"), "Old summary.")

    def test_agent_failure_with_no_old_summary_shows_an_error(self):
        with self.failing():
            response = self.get("long")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIsNone(core.get(self.config.data_dir, "long"))

    def test_page_escapes_the_summary_and_the_title(self):
        with self.reply("<b>bold</b>"):
            body = self.get("long").body
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", body)
        self.assertNotIn("<b>bold", body)
        self.assertNotIn("Long <doc>", body)

    def test_unknown_document_shows_not_found(self):
        response = self.get("nope")
        self.assertEqual(response.status, 404)
        self.assertFalse(self.log.exists())

    def test_refresh_of_unknown_document_shows_an_error(self):
        response = self.refresh("nope")
        self.assertIn('class="error"', response.body)
        self.assertFalse(self.log.exists())

    def test_removed_document_keeps_its_summary_but_does_not_show_it(self):
        with self.reply("Kept summary."):
            self.get("short")
        library.remove(self.config.data_dir, "short")
        self.assertIn("short", self.saved()["summaries"])
        self.assertEqual(self.get("short").status, 404)
        self.assertNotIn("Kept summary.", self.get().body)
        library.add(self.config.data_dir, doc("short", "Short", ["only one passage"]))
        self.log.unlink()
        self.assertIn("Kept summary.", self.get("short").body)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
