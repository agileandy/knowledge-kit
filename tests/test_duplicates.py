"""Card C21 duplicates. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import duplicates as core
from kit.core import library
from kit.core.passages import passage_citations, split_passages
from kit.features import duplicates as duplicates_page

BASE = " ".join(f"w{n}" for n in range(12))  # 12 words give 8 shingles


def doc(doc_id, title, text):
    return {
        "id": doc_id,
        "title": title,
        "path": f"{doc_id}.md",
        "passages": split_passages(text),
        "citations": passage_citations(text),
    }


class ShinglesTest(unittest.TestCase):
    def test_shingles_are_5_word_sequences(self):
        self.assertEqual(
            core.shingles("a b c d e f"),
            {("a", "b", "c", "d", "e"), ("b", "c", "d", "e", "f")},
        )

    def test_case_and_punctuation_are_ignored(self):
        self.assertEqual(core.shingles("The cat, sat on THE mat."), core.shingles("the cat sat on the mat"))

    def test_common_words_are_kept(self):
        self.assertEqual(core.shingles("the cat and the dog"), {("the", "cat", "and", "the", "dog")})

    def test_text_with_less_than_5_words_has_no_shingles(self):
        self.assertEqual(core.shingles("a b c d"), set())
        self.assertEqual(core.shingles(""), set())


class JaccardTest(unittest.TestCase):
    def test_same_sets_give_1(self):
        self.assertEqual(core.jaccard({1, 2}, {1, 2}), 1.0)

    def test_no_shared_items_give_0(self):
        self.assertEqual(core.jaccard({1}, {2}), 0.0)

    def test_value_is_shared_items_divided_by_all_items(self):
        self.assertAlmostEqual(core.jaccard({1, 2, 3}, {2, 3, 4}), 2 / 4)

    def test_empty_sets_give_0(self):
        self.assertEqual(core.jaccard(set(), set()), 0.0)
        self.assertEqual(core.jaccard(set(), {1}), 0.0)


class DuplicatesTest(unittest.TestCase):
    def test_same_passage_in_two_documents_is_a_pair(self):
        pairs = core.duplicates([doc("a", "A", BASE), doc("b", "B", BASE)])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["score"], 1.0)
        self.assertEqual({pairs[0]["first"]["doc_id"], pairs[0]["second"]["doc_id"]}, {"a", "b"})

    def test_similarity_of_exactly_0_6_is_a_pair(self):
        other = " ".join(BASE.split()[:10] + ["x", "y"])  # 6 shared of 10 shingles
        self.assertEqual(core.jaccard(core.shingles(BASE), core.shingles(other)), 0.6)
        pairs = core.duplicates([doc("a", "A", BASE), doc("b", "B", other)])
        self.assertEqual([pair["score"] for pair in pairs], [0.6])

    def test_similarity_below_0_6_is_not_a_pair(self):
        other = " ".join(BASE.split()[:9] + ["x", "y", "z"])  # 5 shared of 11 shingles
        self.assertLess(core.jaccard(core.shingles(BASE), core.shingles(other)), core.THRESHOLD)
        self.assertEqual(core.duplicates([doc("a", "A", BASE), doc("b", "B", other)]), [])

    def test_threshold_is_0_6(self):
        self.assertEqual(core.THRESHOLD, 0.6)

    def test_passages_in_the_same_document_are_not_a_pair(self):
        text = BASE + " " + " ".join(f"filler{n}" for n in range(80)) + " " + BASE
        document = doc("a", "A", text)
        self.assertGreater(len(document["passages"]), 1)
        self.assertEqual(core.duplicates([document]), [])

    def test_different_text_is_not_a_pair(self):
        other = " ".join(f"v{n}" for n in range(12))
        self.assertEqual(core.duplicates([doc("a", "A", BASE), doc("b", "B", other)]), [])

    def test_pair_has_both_citations(self):
        text_a = "# Intro\n\n" + BASE
        text_b = "\n\n## Copy\n" + BASE
        pairs = core.duplicates([doc("a", "Alpha", text_a), doc("b", "Beta", text_b)])
        self.assertEqual(len(pairs), 1)
        first, second = pairs[0]["first"], pairs[0]["second"]
        self.assertEqual(
            (first["title"], first["section"], first["line"], first["index"]), ("Alpha", "Intro", 1, 0)
        )
        self.assertEqual(
            (second["title"], second["section"], second["line"], second["index"]), ("Beta", "Copy", 3, 0)
        )
        self.assertIn(BASE, first["passage"])

    def test_most_similar_pair_is_first(self):
        close = " ".join(BASE.split()[:10] + ["x", "y"])
        pairs = core.duplicates([doc("a", "A", BASE), doc("b", "B", close), doc("c", "C", BASE)])
        self.assertEqual([pair["score"] for pair in pairs], [1.0, 0.6, 0.6])
        self.assertEqual({pairs[0]["first"]["doc_id"], pairs[0]["second"]["doc_id"]}, {"a", "c"})

    def test_short_passages_are_not_pairs(self):
        self.assertEqual(core.duplicates([doc("a", "A", "a b c"), doc("b", "B", "a b c")]), [])

    def test_empty_library_has_no_pairs(self):
        self.assertEqual(core.duplicates([]), [])


class DuplicatesPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        library.add_many(
            self.config.data_dir,
            [
                doc("alpha", "Alpha <b>", "# Intro\n\n" + BASE + " <script>"),
                doc("beta", "Beta", "\n\n## Copy\n" + BASE + " <script>"),
                doc("gamma", "Gamma", "nothing the same here at all in this text"),
            ],
        )
        self.app = App(features=[duplicates_page])

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        response = self.app.dispatch(Request(path="/duplicates", query={}, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_duplicates_is_in_the_menu(self):
        self.assertIn(("/duplicates", "Duplicates"), self.app.menu)

    def test_page_shows_both_citations_of_a_pair(self):
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("Alpha &lt;b&gt; &gt; Intro, line 1", body)
        self.assertIn("Beta &gt; Copy, line 3", body)
        self.assertNotIn("Gamma", body)

    def test_page_shows_the_score(self):
        _, body = self.get()
        score = core.duplicates(library.list_all(self.config.data_dir))[0]["score"]
        self.assertIn(f"{score:.2f}", body)

    def test_page_links_to_each_passage(self):
        _, body = self.get()
        self.assertIn("/passage?id=alpha%3A0", body)
        self.assertIn("/passage?id=beta%3A0", body)

    def test_page_escapes_text(self):
        _, body = self.get()
        self.assertNotIn("<b>", body)
        self.assertNotIn("<script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, "beta")
        _, body = self.get()
        self.assertNotIn("Beta", body)
        self.assertIn("No duplicates", body)

    def test_empty_library_shows_a_message(self):
        for document in library.list_all(self.config.data_dir):
            library.remove(self.config.data_dir, document["id"])
        _, body = self.get()
        self.assertIn("The library is empty", body)


if __name__ == "__main__":
    unittest.main()
