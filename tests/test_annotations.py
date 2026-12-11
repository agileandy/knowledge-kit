"""Card C17 annotations. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import annotations, library, search, store
from kit.features import annotations as annotations_page


def doc(doc_id, title, passages):
    citations = [{"doc_id": doc_id, "section": "", "line": index + 1} for index in range(len(passages))]
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages, "citations": citations}


APPLES = doc("a", "Apples", ["apples are red"])
PEARS = doc("p", "Pears", ["pears are green"])


class AnnotationsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        library.add_many(self.config.data_dir, [APPLES, PEARS])

    def tearDown(self):
        self.tmp.cleanup()

    def dispatch(self, method="GET", query=None, form=None):
        app = App(features=[annotations_page])
        request = Request(method=method, path="/annotations", query=query or {}, form=form or {}, config=self.config)
        return app.dispatch(request)

    def add(self, doc_id, text):
        return self.dispatch("POST", form={"action": "add", "doc": doc_id, "text": text})

    def saved(self):
        return store.load(self.config.data_dir, "annotations", {"annotations": []})["annotations"]


class IndexPageTest(AnnotationsTestCase):
    def test_page_lists_each_document_with_a_link(self):
        body = self.dispatch().body
        self.assertIn('href="/annotations?doc=a"', body)
        self.assertIn("Apples", body)
        self.assertIn("Pears", body)

    def test_page_shows_the_annotation_count(self):
        self.add("a", "one")
        self.add("a", "two")
        self.assertIn("2 annotations", self.dispatch().body)

    def test_empty_library(self):
        library.remove(self.config.data_dir, "a")
        library.remove(self.config.data_dir, "p")
        self.assertIn("The library is empty", self.dispatch().body)


class AddTest(AnnotationsTestCase):
    def test_document_page_has_a_text_field(self):
        response = self.dispatch(query={"doc": "a"})
        self.assertEqual(response.status, 200)
        self.assertIn("Apples", response.body)
        self.assertIn('name="text"', response.body)

    def test_add_saves_text_document_and_date(self):
        self.add("a", "Check the colour of green apples")
        saved = self.saved()
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0]["doc_id"], "a")
        self.assertEqual(saved[0]["text"], "Check the colour of green apples")
        self.assertRegex(saved[0]["date"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}")

    def test_page_shows_annotations_with_dates_newest_first(self):
        with mock.patch.object(annotations, "now", return_value="2026-01-01T10:00:00"):
            self.add("a", "first note")
        with mock.patch.object(annotations, "now", return_value="2026-02-01T10:00:00"):
            self.add("a", "second note")
        body = self.dispatch(query={"doc": "a"}).body
        self.assertLess(body.index("second note"), body.index("first note"))
        self.assertIn("2026-01-01", body)
        self.assertIn("2026-02-01", body)

    def test_page_shows_only_the_annotations_of_its_document(self):
        self.add("a", "about apples")
        self.add("p", "about pears")
        body = self.dispatch(query={"doc": "a"}).body
        self.assertIn("about apples", body)
        self.assertNotIn("about pears", body)

    def test_empty_text_shows_an_error_and_saves_nothing(self):
        response = self.add("a", "   ")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertEqual(self.saved(), [])

    def test_add_to_unknown_document_shows_an_error(self):
        response = self.add("zzz", "note")
        self.assertIn("Document not found", response.body)
        self.assertEqual(self.saved(), [])

    def test_unknown_document_page_is_404(self):
        response = self.dispatch(query={"doc": "zzz"})
        self.assertEqual(response.status, 404)
        self.assertIn("Document not found", response.body)

    def test_page_escapes_annotation_text(self):
        body = self.add("a", "<script>x</script>").body
        self.assertNotIn("<script>x", body)
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", body)


class EditTest(AnnotationsTestCase):
    def test_edit_page_shows_the_old_text(self):
        self.add("a", "old text")
        note_id = self.saved()[0]["id"]
        body = self.dispatch(query={"doc": "a", "edit": str(note_id)}).body
        self.assertIn("old text</textarea>", body)

    def test_edit_changes_the_text_and_keeps_the_date(self):
        with mock.patch.object(annotations, "now", return_value="2026-01-01T10:00:00"):
            self.add("a", "old text")
        note_id = self.saved()[0]["id"]
        with mock.patch.object(annotations, "now", return_value="2026-03-01T10:00:00"):
            body = self.dispatch("POST", form={"action": "edit", "doc": "a", "id": str(note_id), "text": "new"}).body
        saved = self.saved()[0]
        self.assertEqual(saved["text"], "new")
        self.assertEqual(saved["date"], "2026-01-01T10:00:00")
        self.assertEqual(saved["edited"], "2026-03-01T10:00:00")
        self.assertIn("new", body)
        self.assertNotIn("old text", body)

    def test_edit_with_empty_text_shows_an_error_and_keeps_the_old_text(self):
        self.add("a", "old text")
        note_id = self.saved()[0]["id"]
        body = self.dispatch("POST", form={"action": "edit", "doc": "a", "id": str(note_id), "text": " "}).body
        self.assertIn('class="error"', body)
        self.assertEqual(self.saved()[0]["text"], "old text")

    def test_edit_of_unknown_id_shows_an_error(self):
        response = self.dispatch("POST", form={"action": "edit", "doc": "a", "id": "999", "text": "x"})
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)

    def test_edit_of_a_bad_id_shows_an_error(self):
        response = self.dispatch("POST", form={"action": "edit", "doc": "a", "id": "abc", "text": "x"})
        self.assertIn('class="error"', response.body)


class DeleteTest(AnnotationsTestCase):
    def test_delete_removes_one_annotation(self):
        self.add("a", "keep me")
        self.add("a", "delete me")
        target = next(n for n in self.saved() if n["text"] == "delete me")
        body = self.dispatch("POST", form={"action": "delete", "doc": "a", "id": str(target["id"])}).body
        self.assertEqual([n["text"] for n in self.saved()], ["keep me"])
        self.assertNotIn("delete me", body)

    def test_delete_of_unknown_id_changes_nothing(self):
        self.add("a", "note")
        response = self.dispatch("POST", form={"action": "delete", "doc": "a", "id": "999"})
        self.assertIn('class="error"', response.body)
        self.assertEqual(len(self.saved()), 1)

    def test_ids_are_not_used_again_after_a_delete(self):
        self.add("a", "one")
        self.add("a", "two")
        last = max(n["id"] for n in self.saved())
        self.dispatch("POST", form={"action": "delete", "doc": "a", "id": str(last)})
        self.add("a", "three")
        self.assertGreater(max(n["id"] for n in self.saved()), last)


class RemovedDocumentTest(AnnotationsTestCase):
    def test_removed_document_hides_its_annotations_and_keeps_the_data(self):
        self.add("a", "remember this")
        library.remove(self.config.data_dir, "a")
        self.assertEqual(self.dispatch(query={"doc": "a"}).status, 404)
        self.assertNotIn("remember this", self.dispatch().body)
        self.assertEqual(len(self.saved()), 1)

    def test_annotations_come_back_when_the_document_comes_back(self):
        self.add("a", "remember this")
        library.remove(self.config.data_dir, "a")
        library.add(self.config.data_dir, APPLES)
        self.assertIn("remember this", self.dispatch(query={"doc": "a"}).body)


class SearchTest(AnnotationsTestCase):
    def test_search_does_not_include_annotations(self):
        self.add("a", "zebracorn")
        results = search.search(library.list_all(self.config.data_dir), "zebracorn")
        self.assertEqual(results, [])
        self.assertNotIn("zebracorn", (Path(self.config.data_dir) / "library.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
