"""Card C24 quiz. See BACKLOG.md."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store
from kit.core import quiz as core
from kit.core.agent import AgentError
from kit.features import quiz as quiz_page

FIXTURES = Path(__file__).parent / "fixtures"
VALID = FIXTURES / "quiz_valid.json"
INVALID = FIXTURES / "quiz_invalid.txt"


def doc(doc_id, title, passages):
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages, "citations": []}


class QuizTestCase(unittest.TestCase):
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
        self.app = App(features=[quiz_page])

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def reply_file(self, path):
        return mock.patch.dict(os.environ, {"KIT_FAKE_REPLY_FILE": str(path)})

    def reply(self, text):
        return mock.patch.dict(os.environ, {"KIT_FAKE_REPLY": text})

    def failing(self):
        return mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"})

    def get(self, doc_id=None):
        query = {"id": doc_id} if doc_id else {}
        return self.app.dispatch(Request(method="GET", path="/quiz", query=query, config=self.config))

    def refresh(self, doc_id):
        form = {"id": doc_id, "action": "refresh"}
        return self.app.dispatch(Request(method="POST", path="/quiz", form=form, config=self.config))

    def saved(self):
        return store.load(self.config.data_dir, "quiz", {})


class PromptTest(QuizTestCase):
    def test_prompt_asks_for_3_questions_as_json(self):
        prompt = core.build_prompt(library.get(self.config.data_dir, "short"))
        self.assertIn("3 questions", prompt)
        self.assertIn("JSON", prompt)
        self.assertIn('"question"', prompt)
        self.assertIn('"answer"', prompt)
        self.assertIn("only one passage", prompt)

    def test_prompt_uses_only_the_first_20_passages(self):
        prompt = core.build_prompt(library.get(self.config.data_dir, "long"))
        self.assertIn("passage number 19", prompt)
        self.assertNotIn("passage number 20", prompt)

    def test_the_agent_gets_the_prompt(self):
        with self.reply_file(VALID):
            core.make_quiz(self.config, library.get(self.config.data_dir, "short"))
        self.assertIn("only one passage", self.log.read_text(encoding="utf-8"))


class ParseTest(unittest.TestCase):
    def test_valid_reply_gives_3_questions_and_answers(self):
        questions = core.parse_reply(VALID.read_text(encoding="utf-8"))
        self.assertEqual(len(questions), 3)
        self.assertEqual(questions[1], {"question": "Which agent do the tests use?", "answer": "The fake agent."})

    def test_reply_that_is_not_json_raises(self):
        with self.assertRaises(core.QuizError):
            core.parse_reply(INVALID.read_text(encoding="utf-8"))

    def test_json_in_a_code_fence_is_accepted(self):
        text = '```json\n[{"question": "a?", "answer": "b"}, {"question": "c?", "answer": "d"},' \
               ' {"question": "e?", "answer": "f"}]\n```'
        self.assertEqual(len(core.parse_reply(text)), 3)

    def test_object_with_a_questions_list_is_accepted(self):
        text = '{"questions": [{"question": "a?", "answer": "b"}, {"question": "c?", "answer": "d"},' \
               ' {"question": "e?", "answer": "f"}]}'
        self.assertEqual(len(core.parse_reply(text)), 3)

    def test_more_than_3_questions_are_cut_to_3(self):
        items = ", ".join(f'{{"question": "q{n}?", "answer": "a{n}"}}' for n in range(5))
        self.assertEqual(len(core.parse_reply(f"[{items}]")), 3)

    def test_fewer_than_3_questions_raises(self):
        with self.assertRaises(core.QuizError):
            core.parse_reply('[{"question": "a?", "answer": "b"}]')

    def test_wrong_shape_raises(self):
        for text in ('"just a string"', '[1, 2, 3]', '[{"question": "a?"}, {"question": "b?"}, {"question": "c?"}]'):
            with self.subTest(text=text), self.assertRaises(core.QuizError):
                core.parse_reply(text)


class StoreTest(QuizTestCase):
    def test_quiz_is_kept_in_data_quiz_json(self):
        with self.reply_file(VALID):
            core.make_quiz(self.config, library.get(self.config.data_dir, "short"))
        self.assertTrue((self.config.data_dir / "quiz.json").is_file())
        self.assertEqual(len(core.get(self.config.data_dir, "short")), 3)

    def test_invalid_reply_raises_and_keeps_the_old_quiz(self):
        document = library.get(self.config.data_dir, "short")
        with self.reply_file(VALID):
            core.make_quiz(self.config, document)
        with self.reply_file(INVALID), self.assertRaises(core.QuizError):
            core.make_quiz(self.config, document)
        self.assertEqual(core.get(self.config.data_dir, "short")[1]["answer"], "The fake agent.")

    def test_agent_failure_raises(self):
        with self.failing(), self.assertRaises(AgentError):
            core.make_quiz(self.config, library.get(self.config.data_dir, "short"))
        self.assertIsNone(core.get(self.config.data_dir, "short"))


class QuizPageTest(QuizTestCase):
    def test_quiz_is_in_the_menu(self):
        self.assertIn(("/quiz", "Quiz"), self.app.menu)

    def test_list_page_links_to_each_document(self):
        body = self.get().body
        self.assertIn("/quiz?id=long", body)
        self.assertIn("/quiz?id=short", body)
        self.assertIn("Long &lt;doc&gt;", body)
        self.assertFalse(self.log.exists())

    def test_page_shows_each_question_with_its_answer_hidden(self):
        with self.reply_file(VALID):
            response = self.get("short")
        self.assertEqual(response.status, 200)
        body = response.body
        self.assertEqual(body.count("<details"), 3)
        self.assertNotIn("<details open", body)
        self.assertIn("<summary>Which agent do the tests use?</summary>", body)
        question_at = body.index("Which agent do the tests use?")
        answer_at = body.index("The fake agent.")
        self.assertLess(body.rindex("<details", 0, answer_at), question_at)
        self.assertGreater(body.index("</details>", answer_at), answer_at)

    def test_invalid_reply_shows_an_error(self):
        with self.reply_file(INVALID):
            response = self.get("short")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertNotIn("<details", response.body)
        self.assertIsNone(core.get(self.config.data_dir, "short"))

    def test_agent_failure_shows_an_error(self):
        with self.failing():
            response = self.get("short")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)

    def test_page_shows_the_kept_quiz_and_does_not_run_the_agent_again(self):
        with self.reply_file(VALID):
            self.get("short")
        self.log.unlink()
        body = self.get("short").body
        self.assertIn("Which agent do the tests use?", body)
        self.assertFalse(self.log.exists())

    def test_new_quiz_button_gets_new_questions(self):
        with self.reply_file(VALID):
            body = self.get("short").body
        self.assertIn('method="post"', body)
        new = '[{"question": "New one?", "answer": "x"}, {"question": "Two?", "answer": "y"},' \
              ' {"question": "Three?", "answer": "z"}]'
        with self.reply(new):
            body = self.refresh("short").body
        self.assertIn("New one?", body)
        self.assertNotIn("Which agent do the tests use?", body)

    def test_invalid_refresh_shows_an_error_and_keeps_the_old_quiz(self):
        with self.reply_file(VALID):
            self.get("short")
        with self.reply_file(INVALID):
            body = self.refresh("short").body
        self.assertIn('class="error"', body)
        self.assertIn("Which agent do the tests use?", body)

    def test_page_escapes_the_quiz_and_the_title(self):
        with self.reply_file(VALID):
            body = self.get("long").body
        self.assertIn("Escape it &lt;before&gt; it shows it.", body)
        self.assertNotIn("<before>", body)
        self.assertNotIn("Long <doc>", body)

    def test_unknown_document_shows_not_found(self):
        response = self.get("nope")
        self.assertEqual(response.status, 404)
        self.assertIn('class="error"', response.body)
        self.assertFalse(self.log.exists())

    def test_removed_document_keeps_its_quiz_but_does_not_show_it(self):
        with self.reply_file(VALID):
            self.get("short")
        library.remove(self.config.data_dir, "short")
        self.assertIn("short", self.saved()["quizzes"])
        self.assertEqual(self.get("short").status, 404)
        library.add(self.config.data_dir, doc("short", "Short", ["only one passage"]))
        self.log.unlink()
        self.assertIn("Which agent do the tests use?", self.get("short").body)
        self.assertFalse(self.log.exists())


if __name__ == "__main__":
    unittest.main()
