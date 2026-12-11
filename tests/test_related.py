"""Card C20 related. See BACKLOG.md."""

import math
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.core import related as core
from kit.core.passages import split_passages
from kit.features import related as related_page


def doc(doc_id, title, text):
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": split_passages(text), "citations": []}


class WordCountsTest(unittest.TestCase):
    def test_common_words_are_not_counted(self):
        counts = core.word_counts(doc("a", "A", "The cat and the Cat sat on a mat."))
        self.assertEqual(counts, {"cat": 2, "sat": 1, "mat": 1})

    def test_overlap_of_passages_is_not_counted_twice(self):
        text = " ".join(f"w{n}" for n in range(200))
        document = doc("a", "A", text)
        self.assertGreater(len(document["passages"]), 1)
        counts = core.word_counts(document)
        self.assertEqual(len(counts), 200)
        self.assertEqual(set(counts.values()), {1})

    def test_document_with_no_passages_has_no_counts(self):
        self.assertEqual(core.word_counts(doc("a", "A", "")), {})


class CosineTest(unittest.TestCase):
    def test_same_counts_give_1(self):
        self.assertAlmostEqual(core.cosine({"cat": 2, "dog": 1}, {"cat": 2, "dog": 1}), 1.0)

    def test_no_shared_words_give_0(self):
        self.assertEqual(core.cosine({"cat": 1}, {"dog": 1}), 0.0)

    def test_value_is_the_cosine_of_the_count_vectors(self):
        expected = (2 * 1) / (math.sqrt(2**2 + 1**2) * math.sqrt(1**2 + 3**2))
        self.assertAlmostEqual(core.cosine({"cat": 2, "dog": 1}, {"cat": 1, "fish": 3}), expected)

    def test_empty_counts_give_0(self):
        self.assertEqual(core.cosine({}, {"cat": 1}), 0.0)
        self.assertEqual(core.cosine({}, {}), 0.0)


class RelatedTest(unittest.TestCase):
    def setUp(self):
        self.documents = [
            doc("garden", "Garden", "roses tulips soil compost roses"),
            doc("flowers", "Flowers", "roses tulips daisies"),
            doc("soil", "Soil", "soil compost worms"),
            doc("cars", "Cars", "engine wheels brakes"),
        ]

    def test_document_itself_is_not_in_the_list(self):
        ids = [result["doc_id"] for result in core.related(self.documents, "garden")]
        self.assertNotIn("garden", ids)

    def test_most_similar_document_is_first(self):
        results = core.related(self.documents, "garden")
        self.assertEqual([result["doc_id"] for result in results], ["flowers", "soil"])
        self.assertGreaterEqual(results[0]["score"], results[1]["score"])

    def test_score_is_the_cosine_similarity(self):
        results = core.related(self.documents, "garden")
        garden = core.word_counts(self.documents[0])
        flowers = core.word_counts(self.documents[1])
        self.assertAlmostEqual(results[0]["score"], core.cosine(garden, flowers), places=3)

    def test_document_with_no_shared_words_is_not_in_the_list(self):
        ids = [result["doc_id"] for result in core.related(self.documents, "garden")]
        self.assertNotIn("cars", ids)

    def test_list_has_a_maximum_of_5_documents(self):
        documents = [doc(f"d{n}", f"Doc {n}", f"roses topic{n}") for n in range(8)]
        self.assertEqual(core.MAX_RELATED, 5)
        self.assertEqual(len(core.related(documents, "d0")), 5)

    def test_equal_scores_are_sorted_by_title(self):
        documents = [doc("x", "X", "roses"), doc("b", "Beta", "roses"), doc("a", "alpha", "roses")]
        self.assertEqual([result["title"] for result in core.related(documents, "x")], ["alpha", "Beta"])

    def test_unknown_document_gives_an_empty_list(self):
        self.assertEqual(core.related(self.documents, "nope"), [])


class RelatedPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        library.add_many(
            self.config.data_dir,
            [
                doc("garden", "Garden <b>", "roses tulips soil compost roses"),
                doc("flowers", "Flowers <i>", "roses tulips daisies"),
                doc("soil", "Soil", "soil compost worms"),
                doc("cars", "Cars", "engine wheels brakes"),
            ],
        )
        self.app = App(features=[related_page])

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, doc_id=None):
        query = {"id": doc_id} if doc_id else {}
        response = self.app.dispatch(Request(path="/related", query=query, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_related_is_in_the_menu(self):
        self.assertIn(("/related", "Related"), self.app.menu)

    def test_list_page_links_to_each_document(self):
        response, body = self.get()
        self.assertEqual(response.status, 200)
        for doc_id in ("garden", "flowers", "soil", "cars"):
            self.assertIn(f"/related?id={doc_id}", body)

    def test_document_page_shows_related_documents_with_a_score(self):
        response, body = self.get("garden")
        self.assertEqual(response.status, 200)
        self.assertIn("Flowers", body)
        self.assertIn("Soil", body)
        self.assertNotIn("Cars", body)
        score = core.related(library.list_all(self.config.data_dir), "garden")[0]["score"]
        self.assertIn(f"{score:.3f}", body)

    def test_document_page_does_not_list_the_document_itself(self):
        _, body = self.get("garden")
        self.assertNotIn("/related?id=garden", body)

    def test_page_escapes_titles(self):
        _, body = self.get("garden")
        self.assertNotIn("<b>", body)
        self.assertNotIn("<i>", body)
        self.assertIn("Flowers &lt;i&gt;", body)

    def test_document_with_no_related_documents_shows_a_message(self):
        _, body = self.get("cars")
        self.assertIn("No related documents", body)

    def test_unknown_document_shows_not_found(self):
        response, body = self.get("nope")
        self.assertEqual(response.status, 404)
        self.assertIn('class="error"', body)

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, "flowers")
        _, body = self.get("garden")
        self.assertNotIn("Flowers", body)
        self.assertIn("Soil", body)
        self.assertEqual(self.get("flowers")[0].status, 404)

    def test_empty_library_shows_a_message(self):
        for document in library.list_all(self.config.data_dir):
            library.remove(self.config.data_dir, document["id"])
        _, body = self.get()
        self.assertIn("The library is empty", body)


if __name__ == "__main__":
    unittest.main()
