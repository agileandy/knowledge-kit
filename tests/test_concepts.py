"""Card C26 concepts. See BACKLOG.md."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import concepts as core
from kit.core import library, store
from kit.core.agent import run_agent
from kit.features import concepts as concepts_page

FIXTURES = Path(__file__).parent / "fixtures"
VALID = FIXTURES / "concepts_valid.json"
OTHER = FIXTURES / "concepts_other.json"
INVALID = FIXTURES / "concepts_invalid.txt"

ALPHA = [
    "The fake agent gives a fixed reply.",
    "Each passage has a citation.",
    "No match here.",
    "A FAKE AGENT is used in tests.",
]
BETA = ["Search the library for a passage.", "Nothing to see."]


def doc(doc_id, title, passages):
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages, "citations": []}


class ConceptsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.log = root / "prompt.txt"
        self.env = mock.patch.dict(os.environ, {"KIT_FAKE_LOG": str(self.log)})
        self.env.start()
        for name in ("KIT_FAKE_REPLY", "KIT_FAKE_REPLY_FILE", "KIT_FAKE_EXIT", "KIT_FAKE_SLEEP"):
            os.environ.pop(name, None)
        library.add_many(self.config.data_dir, [doc("alpha", "Alpha <doc>", ALPHA), doc("beta", "Beta", BETA)])
        self.app = App(features=[concepts_page])

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def document(self, doc_id):
        return library.get(self.config.data_dir, doc_id)

    def reply_file(self, path):
        return mock.patch.dict(os.environ, {"KIT_FAKE_REPLY_FILE": str(path)})

    def replies_by_title(self, files):
        """Run the fake agent with a different reply file for each document, found from the title in the prompt."""

        def run(config, prompt):
            reply = next(path for title, path in files.items() if f"Title: {title}\n" in prompt)
            with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY_FILE": str(reply)}):
                return run_agent(config, prompt)

        return mock.patch.object(core, "run_agent", side_effect=run)

    def get(self):
        return self.app.dispatch(Request(method="GET", path="/concepts", config=self.config))

    def post(self, form):
        return self.app.dispatch(Request(method="POST", path="/concepts", form=form, config=self.config))

    def saved(self):
        return store.load(self.config.data_dir, "concepts", {})

    def by_name(self):
        return {concept["name"]: concept for concept in core.all_concepts(self.config.data_dir)}


class PromptTest(ConceptsTestCase):
    def test_prompt_asks_for_3_to_10_concepts_as_json(self):
        prompt = core.build_prompt(self.document("alpha"))
        self.assertIn("3 to 10", prompt)
        self.assertIn("JSON", prompt)
        self.assertIn('"name"', prompt)
        self.assertIn('"description"', prompt)
        self.assertIn("Title: Alpha <doc>", prompt)
        self.assertIn("A FAKE AGENT is used in tests.", prompt)

    def test_the_agent_gets_the_prompt(self):
        with self.reply_file(VALID):
            core.extract(self.config, self.document("alpha"))
        self.assertIn("Each passage has a citation.", self.log.read_text(encoding="utf-8"))


class ParseTest(unittest.TestCase):
    def test_names_are_lower_case_with_no_outer_spaces_and_same_names_are_one(self):
        concepts = core.parse_reply(VALID.read_text(encoding="utf-8"))
        self.assertEqual([c["name"] for c in concepts], ["fake agent", "passage", "citation", "<escape>"])
        self.assertEqual(concepts[0]["description"], "A test agent that gives a fixed reply.")

    def test_reply_that_is_not_json_raises(self):
        with self.assertRaises(core.ConceptsError):
            core.parse_reply(INVALID.read_text(encoding="utf-8"))

    def test_json_in_a_code_fence_is_accepted(self):
        text = '```json\n[{"name": "A", "description": "a"}, {"name": "B", "description": "b"}]\n```'
        self.assertEqual([c["name"] for c in core.parse_reply(text)], ["a", "b"])

    def test_object_with_a_concepts_list_is_accepted(self):
        text = '{"concepts": [{"name": "A", "description": "a"}]}'
        self.assertEqual(core.parse_reply(text), [{"name": "a", "description": "a"}])

    def test_more_than_10_concepts_are_cut_to_10(self):
        items = ", ".join(f'{{"name": "c{n}", "description": "d"}}' for n in range(15))
        self.assertEqual(len(core.parse_reply(f"[{items}]")), 10)

    def test_missing_description_is_empty(self):
        self.assertEqual(core.parse_reply('[{"name": "A"}]'), [{"name": "a", "description": ""}])

    def test_wrong_shape_raises(self):
        for text in ('"just a string"', "[1, 2, 3]", '[{"description": "no name"}]', '[{"name": "   "}]', "[]"):
            with self.subTest(text=text), self.assertRaises(core.ConceptsError):
                core.parse_reply(text)


class PassagesTest(unittest.TestCase):
    def test_passage_ids_of_the_passages_that_contain_the_name_in_any_case(self):
        document = doc("alpha", "Alpha", ALPHA)
        self.assertEqual(core.passages_with(document, "fake agent"), ["alpha:0", "alpha:3"])
        self.assertEqual(core.passages_with(document, "citation"), ["alpha:1"])
        self.assertEqual(core.passages_with(document, "graph"), [])


class StoreTest(ConceptsTestCase):
    def test_concepts_are_kept_in_data_concepts_json_with_their_passages(self):
        with self.reply_file(VALID):
            self.assertIsNone(core.extract(self.config, self.document("alpha")))
        self.assertTrue((self.config.data_dir / "concepts.json").is_file())
        kept = self.saved()["documents"]["alpha"]["concepts"]
        self.assertEqual(kept[0], {
            "name": "fake agent",
            "description": "A test agent that gives a fixed reply.",
            "passages": ["alpha:0", "alpha:3"],
        })

    def test_same_concept_in_two_documents_is_one_concept(self):
        with self.replies_by_title({"Alpha <doc>": VALID, "Beta": OTHER}):
            core.extract_all(self.config)
        concepts = self.by_name()
        self.assertEqual(concepts["passage"]["documents"], ["alpha", "beta"])
        self.assertEqual(concepts["passage"]["passages"], ["alpha:1", "beta:0"])
        self.assertEqual(concepts["fake agent"]["documents"], ["alpha"])
        self.assertEqual(concepts["search"]["passages"], ["beta:0"])
        self.assertEqual(len(concepts), 6)

    def test_invalid_reply_records_an_error_and_continues_with_the_next_document(self):
        with self.replies_by_title({"Alpha <doc>": INVALID, "Beta": OTHER}):
            errors = core.extract_all(self.config)
        self.assertIn("alpha", errors)
        self.assertNotIn("beta", errors)
        self.assertIn("not valid JSON", self.saved()["documents"]["alpha"]["error"])
        self.assertIn("alpha", core.errors(self.config.data_dir))
        self.assertEqual(sorted(self.by_name()), ["library", "passage", "search"])

    def test_agent_failure_records_an_error_and_continues(self):
        def run(config, prompt):
            if "Title: Beta\n" in prompt:
                with mock.patch.dict(os.environ, {"KIT_FAKE_REPLY_FILE": str(OTHER)}):
                    return run_agent(config, prompt)
            with mock.patch.dict(os.environ, {"KIT_FAKE_EXIT": "3"}):
                return run_agent(config, prompt)

        with mock.patch.object(core, "run_agent", side_effect=run):
            errors = core.extract_all(self.config)
        self.assertEqual(list(errors), ["alpha"])
        self.assertIn("search", self.by_name())

    def test_an_error_keeps_the_old_concepts_and_a_new_success_clears_the_error(self):
        with self.reply_file(VALID):
            core.extract(self.config, self.document("alpha"))
        with self.reply_file(INVALID):
            self.assertIsNotNone(core.extract(self.config, self.document("alpha")))
        self.assertIn("fake agent", self.by_name())
        with self.reply_file(VALID):
            core.extract(self.config, self.document("alpha"))
        self.assertEqual(core.errors(self.config.data_dir), {})

    def test_removed_document_keeps_its_concepts_but_they_do_not_show(self):
        with self.reply_file(VALID):
            core.extract(self.config, self.document("alpha"))
        library.remove(self.config.data_dir, "alpha")
        self.assertIn("alpha", self.saved()["documents"])
        self.assertEqual(core.all_concepts(self.config.data_dir), [])
        library.add(self.config.data_dir, doc("alpha", "Alpha <doc>", ALPHA))
        self.assertIn("fake agent", self.by_name())


class ConceptsPageTest(ConceptsTestCase):
    def test_concepts_is_in_the_menu(self):
        self.assertIn(("/concepts", "Concepts"), self.app.menu)

    def test_page_has_a_button_for_one_document_and_a_button_for_all(self):
        body = self.get().body
        self.assertIn('value="one"', body)
        self.assertIn('value="all"', body)
        self.assertIn('<option value="alpha">Alpha &lt;doc&gt;</option>', body)
        self.assertNotIn("Alpha <doc>", body)
        self.assertFalse(self.log.exists())

    def test_one_document_button_gets_its_concepts(self):
        with self.reply_file(VALID):
            response = self.post({"action": "one", "id": "alpha"})
        self.assertEqual(response.status, 200)
        self.assertIn("fake agent", response.body)
        self.assertIsNone(core.get(self.config.data_dir, "beta"))

    def test_all_documents_button_lists_each_concept_with_its_document_count(self):
        with self.replies_by_title({"Alpha <doc>": VALID, "Beta": OTHER}):
            self.post({"action": "all"})
        body = self.get().body
        self.assertIn('<tr><td>passage</td><td>A short part of a document.</td><td>2</td></tr>', body)
        self.assertIn('<tr><td>search</td>', body)
        self.assertLess(body.index("<td>passage</td>"), body.index("<td>search</td>"))

    def test_page_escapes_the_concepts(self):
        with self.reply_file(VALID):
            body = self.post({"action": "one", "id": "alpha"}).body
        self.assertIn("&lt;escape&gt;", body)
        self.assertIn("&lt;before&gt;", body)
        self.assertNotIn("<escape>", body)
        self.assertNotIn("<before>", body)

    def test_invalid_reply_shows_an_error_for_the_document(self):
        with self.reply_file(INVALID):
            response = self.post({"action": "one", "id": "alpha"})
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("Alpha &lt;doc&gt;", response.body)

    def test_unknown_document_shows_not_found(self):
        response = self.post({"action": "one", "id": "nope"})
        self.assertEqual(response.status, 404)
        self.assertIn('class="error"', response.body)
        self.assertFalse(self.log.exists())

    def test_empty_library_shows_a_message(self):
        library.remove(self.config.data_dir, "alpha")
        library.remove(self.config.data_dir, "beta")
        body = self.get().body
        self.assertIn("The library is empty.", body)


if __name__ == "__main__":
    unittest.main()
