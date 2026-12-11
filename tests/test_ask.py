"""Card C05 ask. See BACKLOG.md."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import agent, library
from kit.core.agent import AgentError, run_agent
from kit.core.ask import MAX_PASSAGES, ask, build_prompt, cited_numbers
from kit.features import ask as ask_page

PROJECT = Path(__file__).resolve().parent.parent


def doc(doc_id, title, passages, sections=None):
    citations = [
        {"doc_id": doc_id, "section": (sections or {}).get(index, ""), "line": index * 10 + 1}
        for index in range(len(passages))
    ]
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages, "citations": citations}


class AskTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.log = root / "prompt.txt"
        self.env = mock.patch.dict(os.environ, {"KIT_FAKE_LOG": str(self.log)})
        self.env.start()
        for name in ("KIT_FAKE_REPLY", "KIT_FAKE_REPLY_FILE", "KIT_FAKE_EXIT", "KIT_FAKE_SLEEP"):
            os.environ.pop(name, None)

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def add_docs(self, *documents):
        library.add_many(self.config.data_dir, list(documents))

    def add_seven_apple_passages(self):
        self.add_docs(
            doc("a", "Apples", [f"apples passage number {n}" for n in range(4)], sections={0: "Red"}),
            doc("b", "Orchard", [f"apples orchard note {n}" for n in range(3)]),
        )

    def get(self, question):
        app = App(features=[ask_page])
        return app.dispatch(Request(method="GET", path="/ask", query={"q": question}, config=self.config))


class PromptTest(AskTestCase):
    def test_prompt_has_the_question_and_all_5_passages_numbered(self):
        self.add_seven_apple_passages()
        ask(self.config, "Tell me about apples")
        prompt = self.log.read_text(encoding="utf-8")
        self.assertIn("Tell me about apples", prompt)
        results = [line for line in prompt.splitlines() if line.startswith("[")]
        self.assertEqual([line[:3] for line in results], ["[1]", "[2]", "[3]", "[4]", "[5]"])
        self.assertEqual(prompt.count("apples passage number") + prompt.count("apples orchard note"), 5)

    def test_prompt_tells_the_ai_to_use_only_these_passages_and_cite_by_number(self):
        prompt = build_prompt("Why?", [{"title": "T", "passage": "p", "section": "", "line": None}])
        self.assertIn("only", prompt.lower())
        self.assertIn("cite", prompt.lower())
        self.assertIn("[1] T\np", prompt)

    def test_only_the_5_best_passages_go_to_the_agent(self):
        self.add_seven_apple_passages()
        result = ask(self.config, "apples")
        self.assertEqual(MAX_PASSAGES, 5)
        self.assertEqual(len(result["passages"]), 5)
        self.assertNotIn("[6]", self.log.read_text(encoding="utf-8"))


class CitedNumbersTest(unittest.TestCase):
    def test_numbers_in_order_of_first_use_without_repeats(self):
        self.assertEqual(cited_numbers("See [3] and [1], also [3].", 5), [3, 1])

    def test_numbers_outside_the_passages_are_ignored(self):
        self.assertEqual(cited_numbers("See [0], [6] and [2].", 5), [2])

    def test_grouped_citations(self):
        self.assertEqual(cited_numbers("Both agree [1, 4].", 5), [1, 4])


class AgentTest(AskTestCase):
    def test_reply_is_the_agent_output(self):
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "Hello [1]"}):
            self.assertEqual(run_agent(self.config, "prompt"), "Hello [1]")

    def test_prompt_goes_on_standard_input_without_a_prompt_placeholder(self):
        run_agent(self.config, "the prompt text")
        self.assertEqual(self.log.read_text(encoding="utf-8"), "the prompt text")

    def test_agent_runs_in_an_empty_folder_with_the_project_on_the_python_path(self):
        with mock.patch.object(agent.subprocess, "run", wraps=subprocess.run) as run:
            run_agent(self.config, "prompt")
        kwargs = run.call_args.kwargs
        self.assertNotEqual(Path(kwargs["cwd"]).resolve(), PROJECT)
        self.assertTrue(kwargs["env"]["PYTHONPATH"].startswith(str(PROJECT)))

    def test_failure_raises_agent_error(self):
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"}), self.assertRaises(AgentError):
            run_agent(self.config, "prompt")

    def test_time_limit_raises_agent_error(self):
        self.config.agent_timeout = 0.5
        with mock.patch.dict(os.environ, {"KIT_FAKE_SLEEP": "3"}), self.assertRaises(AgentError):
            run_agent(self.config, "prompt")

    def test_missing_command_raises_agent_error(self):
        self.config.agent_command = ["no-such-agent-command-c05"]
        with self.assertRaises(AgentError):
            run_agent(self.config, "prompt")

    def test_empty_reply_raises_agent_error(self):
        self.config.agent_command = [sys.executable, "-c", "pass"]
        with self.assertRaises(AgentError):
            run_agent(self.config, "prompt")


class AskPageTest(AskTestCase):
    def test_page_has_a_question_field(self):
        response = self.get("")
        self.assertEqual(response.status, 200)
        self.assertIn('name="q"', response.body)

    def test_page_shows_the_answer_and_each_cited_passage_with_its_citation(self):
        self.add_docs(doc("a", "Apples", ["apples are red", "pears are green"], sections={0: "Colour"}))
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "Apples are red [1]."}):
            body = self.get("What colour are apples?").body
        self.assertIn("Apples are red [1].", body)
        self.assertIn("Apples &gt; Colour, line 1", body)
        self.assertIn("apples are red", body)

    def test_page_does_not_show_a_passage_that_the_answer_does_not_cite(self):
        self.add_docs(doc("a", "A", ["apples are red"]), doc("b", "B", ["apples grow on trees"]))
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "Only one source [2]."}):
            body = self.get("apples").body
        shown = ask(self.config, "apples")["passages"]
        self.assertIn(shown[1]["passage"], body)
        self.assertNotIn(shown[0]["passage"], body)

    def test_agent_failure_shows_an_error_message(self):
        self.add_docs(doc("a", "A", ["apples are red"]))
        with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"}):
            response = self.get("apples")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)

    def test_time_limit_shows_an_error_message(self):
        self.add_docs(doc("a", "A", ["apples are red"]))
        self.config.agent_timeout = 0.5
        with mock.patch.dict(os.environ, {"KIT_FAKE_SLEEP": "3"}):
            response = self.get("apples")
        self.assertIn('class="error"', response.body)

    def test_missing_agent_command_shows_an_error_message(self):
        self.add_docs(doc("a", "A", ["apples are red"]))
        self.config.agent_command = ["no-such-agent-command-c05"]
        self.assertIn('class="error"', self.get("apples").body)

    def test_no_matching_passages_shows_a_message_and_does_not_run_the_agent(self):
        self.add_docs(doc("a", "A", ["apples are red"]))
        body = self.get("zebras").body
        self.assertIn("Nothing in your library matches this question", body)
        self.assertFalse(self.log.exists())

    def test_page_escapes_the_answer_and_the_passages(self):
        self.add_docs(doc("a", "A", ["apples <script>x</script>"]))
        with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": "<b>bold</b> [1]"}):
            body = self.get("apples").body
        self.assertNotIn("<script>x", body)
        self.assertNotIn("<b>bold", body)
        self.assertIn("&lt;b&gt;bold&lt;/b&gt;", body)


if __name__ == "__main__":
    unittest.main()
