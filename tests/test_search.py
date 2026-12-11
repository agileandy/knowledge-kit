"""Card C03 search. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.core.search import MAX_RESULTS, search, tokens


def doc(doc_id, title, passages):
    return {"id": doc_id, "title": title, "path": f"{doc_id}.md", "passages": passages}


class TokensTest(unittest.TestCase):
    def test_tokens_are_lower_case_words_without_common_words(self):
        self.assertEqual(tokens("The Cat and the HAT is here"), ["cat", "hat"])

    def test_tokens_split_on_punctuation(self):
        self.assertEqual(tokens("RAG, keyword-search! 2026"), ["rag", "keyword", "search", "2026"])


class SearchTest(unittest.TestCase):
    def test_best_match_is_first(self):
        documents = [
            doc("a", "A", ["apples are red", "nothing here"]),
            doc("b", "B", ["apples apples apples and pears"]),
        ]
        results = search(documents, "apples")
        self.assertEqual([r["passage"] for r in results][0], "apples apples apples and pears")
        self.assertEqual(len(results), 2)
        self.assertGreater(results[0]["score"], results[1]["score"])

    def test_result_has_document_title_passage_and_score(self):
        [result] = search([doc("a", "Fruit", ["apples are red"])], "apples")
        self.assertEqual(result["doc_id"], "a")
        self.assertEqual(result["title"], "Fruit")
        self.assertEqual(result["passage"], "apples are red")
        self.assertEqual(result["index"], 0)
        self.assertGreater(result["score"], 0)

    def test_upper_and_lower_case_give_the_same_score(self):
        documents = [doc("a", "A", ["Apples are RED"]), doc("b", "B", ["pears"])]
        lower = search(documents, "apples red")
        upper = search(documents, "APPLES Red")
        self.assertEqual(lower, upper)
        self.assertEqual(len(lower), 1)

    def test_common_words_do_not_add_to_the_score(self):
        documents = [doc("a", "A", ["the cat is here"]), doc("b", "B", ["a cat"])]
        with_common = search(documents, "the cat is")
        without = search(documents, "cat")
        self.assertEqual([r["score"] for r in with_common], [r["score"] for r in without])

    def test_query_of_only_common_words_gives_no_results(self):
        self.assertEqual(search([doc("a", "A", ["the cat is here"])], "the and is"), [])

    def test_passage_with_score_zero_is_not_in_the_results(self):
        results = search([doc("a", "A", ["apples", "pears"])], "apples")
        self.assertEqual([r["passage"] for r in results], ["apples"])

    def test_maximum_of_ten_results(self):
        passages = [f"apples {'x ' * n}" for n in range(15)]
        results = search([doc("a", "A", passages)], "apples")
        self.assertEqual(MAX_RESULTS, 10)
        self.assertEqual(len(results), 10)
        scores = [r["score"] for r in results]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_rare_word_scores_more_than_frequent_word(self):
        documents = [doc("a", "A", ["apples rare", "apples", "apples", "apples"])]
        results = search(documents, "apples rare")
        self.assertEqual(results[0]["passage"], "apples rare")

    def test_empty_query_or_empty_library_gives_no_results(self):
        self.assertEqual(search([doc("a", "A", ["apples"])], "   "), [])
        self.assertEqual(search([], "apples"), [])


class SearchPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        library.add_many(self.config.data_dir, [
            doc("a", "Fruit <b>notes</b>", ["apples are <i>red</i>"]),
            doc("b", "Veg", ["carrots are orange"]),
        ])
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, query=None):
        params = {} if query is None else {"q": query}
        return self.app.dispatch(Request(path="/search", query=params, config=self.config))

    def test_search_is_in_the_menu(self):
        self.assertIn(("/search", "Search"), self.app.menu)

    def test_page_has_a_query_field(self):
        body = self.get().body
        self.assertIn('name="q"', body)
        self.assertIn('action="/search"', body)

    def test_empty_query_shows_type_a_query(self):
        self.assertIn("Type a query", self.get().body)
        self.assertIn("Type a query", self.get("  ").body)

    def test_no_matches_shows_no_results(self):
        self.assertIn("No results", self.get("bananas").body)

    def test_result_shows_title_score_and_passage_escaped(self):
        response = self.get("apples")
        self.assertEqual(response.status, 200)
        body = response.body
        self.assertIn("Fruit &lt;b&gt;notes&lt;/b&gt;", body)
        self.assertIn("apples are &lt;i&gt;red&lt;/i&gt;", body)
        self.assertIn("Score", body)
        self.assertNotIn("<i>red</i>", body)
        self.assertNotIn("Veg", body.split("</nav>", 1)[1])

    def test_query_field_keeps_the_query_escaped(self):
        body = self.get('"><script>').body
        self.assertNotIn("<script>", body)
        self.assertIn("&quot;&gt;&lt;script&gt;", body)


if __name__ == "__main__":
    unittest.main()
