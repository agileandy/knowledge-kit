"""Card C05 ask. The tests use the fake agent. They never call a real agent."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import agent, ask, library


class AskTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library", agent_timeout=10)
        self.log = root / "prompt.txt"
        self.env = mock.patch.dict(os.environ, {"KIT_FAKE_LOG": str(self.log)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def add(self, path, title, text):
        library.add(self.config.data_dir, library.make_document(path, title, text))

    def add_harness_documents(self, count=6):
        for number in range(count):
            self.add(f"{number}.md", f"Doc {number}", f"# Part {number}\nThe harness runs agent number {number}.")

    def page(self, question):
        request = Request(method="POST", path="/ask", form={"question": question}, config=self.config)
        return App().dispatch(request)

    def test_prompt_has_the_question_and_five_numbered_passages(self):
        self.add_harness_documents()
        ask.ask(self.config, "What does the harness run?")
        prompt = self.log.read_text(encoding="utf-8")
        self.assertIn("What does the harness run?", prompt)
        for number in range(1, 6):
            self.assertIn(f"[{number}]", prompt)
        self.assertNotIn("[6]", prompt)
        self.assertIn("only", prompt.lower())

    def test_answer_has_the_cited_passages(self):
        self.add_harness_documents(2)
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "It runs agents [2]."}):
            result = ask.ask(self.config, "harness")
        self.assertEqual(result["answer"], "It runs agents [2].")
        self.assertEqual(result["cited"], [2])

    def test_page_shows_the_answer_and_the_citation(self):
        self.add("a.md", "Guide", "# Harness\nThe harness runs agents.")
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "It runs agents [1]."}):
            body = self.page("What does the harness do?").body
        self.assertIn("It runs agents [1].", body)
        self.assertIn("Guide &gt; Harness, line 1", body)

    def test_agent_failure_shows_an_error_message(self):
        self.add("a.md", "Guide", "The harness runs agents.")
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "2"}):
            response = self.page("harness")
        self.assertEqual(response.status, 200)
        self.assertIn("The agent failed", response.body)

    def test_time_limit_shows_an_error_message(self):
        self.add("a.md", "Guide", "The harness runs agents.")
        self.config.agent_timeout = 0.5
        with mock.patch.dict(os.environ, {"KIT_FAKE_SLEEP": "5"}):
            body = self.page("harness").body
        self.assertIn("did not reply", body)

    def test_no_matching_passages_does_not_run_the_agent(self):
        self.add("a.md", "Guide", "The harness runs agents.")
        body = self.page("bread flour").body
        self.assertIn("Nothing in your library matches this question", body)
        self.assertFalse(self.log.exists())


class RunAgentTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.log = Path(self.tmp.name) / "prompt.txt"

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, command):
        config = Config(agent_command=command, agent_timeout=10)
        with mock.patch.dict(os.environ, {"KIT_FAKE_LOG": str(self.log)}):
            return agent.run_agent(config, "the prompt")

    def test_prompt_goes_in_the_placeholder(self):
        self.run_with(["{python}", "-m", "kit.testing.fake_agent", "{prompt}"])
        self.assertEqual(self.log.read_text(encoding="utf-8"), "the prompt")

    def test_prompt_goes_to_standard_input_with_no_placeholder(self):
        self.run_with(["{python}", "-m", "kit.testing.fake_agent"])
        self.assertEqual(self.log.read_text(encoding="utf-8"), "the prompt")

    def test_agent_runs_in_an_empty_folder(self):
        reply = self.run_with(["{python}", "-c", "import os; print(sorted(os.listdir('.')))"])
        self.assertEqual(reply, "[]")

    def test_unknown_command_gives_an_agent_error(self):
        with self.assertRaises(agent.AgentError):
            self.run_with(["no-such-agent-command-xyz", "{prompt}"])


if __name__ == "__main__":
    unittest.main()
