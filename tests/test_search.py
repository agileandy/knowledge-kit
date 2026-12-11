"""Card C03 search. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.core.passages import passage_citations, split_passages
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


class PassageCitationsTest(unittest.TestCase):
    """Card C04 citations: each passage keeps its section heading and its start line."""

    def test_one_citation_for_each_passage(self):
        text = "\n".join(f"w{n}" for n in range(10))
        citations = passage_citations(text, size=4, overlap=1)
        self.assertEqual(len(citations), len(split_passages(text, size=4, overlap=1)))

    def test_start_line_is_the_line_of_the_first_word(self):
        text = "\n".join(f"w{n}" for n in range(10))  # word n is on line n + 1
        citations = passage_citations(text, size=4, overlap=1)
        self.assertEqual([c["line"] for c in citations], [1, 4, 7])

    def test_blank_lines_count_as_lines(self):
        [citation] = passage_citations("\n\n\nfirst word")
        self.assertEqual(citation["line"], 4)

    def test_section_is_the_nearest_heading_above_the_passage(self):
        text = "# Top\na b c\n## Middle\nd e f"
        # passages: "# Top a b" (line 1), "c ## Middle d" (line 2), "e f" (line 4)
        citations = passage_citations(text, size=4, overlap=0)
        self.assertEqual([c["section"] for c in citations], ["Top", "Top", "Middle"])

    def test_passage_that_starts_on_a_heading_line_is_in_that_section(self):
        text = "# A\nx\n# B\ny"
        # passages: "# A" (line 1), "x #" (line 2), "B y" (line 3)
        citations = passage_citations(text, size=2, overlap=0)
        self.assertEqual([(c["section"], c["line"]) for c in citations], [("A", 1), ("A", 2), ("B", 3)])

    def test_section_changes_after_a_new_heading(self):
        text = "# One\nalpha beta\n\n# Two\ngamma delta epsilon zeta"
        citations = passage_citations(text, size=3, overlap=0)
        # passages: "# One alpha" (line 1), "beta # Two" (line 2), "gamma delta epsilon" (line 5), "zeta" (line 5)
        self.assertEqual([(c["section"], c["line"]) for c in citations],
                         [("One", 1), ("One", 2), ("Two", 5), ("Two", 5)])

    def test_no_heading_gives_an_empty_section(self):
        [citation] = passage_citations("plain text\n#hashtag is not a heading")
        self.assertEqual(citation["section"], "")

    def test_empty_text_gives_no_citations(self):
        self.assertEqual(passage_citations("  \n "), [])


class IngestCitationsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.library_dir = root / "library"
        self.data_dir = root / "data"
        self.library_dir.mkdir()
        (self.library_dir / "a.md").write_text("# Title\nintro\n\n## Part\n" + "word " * 100, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_each_passage_keeps_document_id_section_and_line(self):
        library.ingest(self.library_dir, self.data_dir)
        [document] = library.list_all(self.data_dir)
        self.assertEqual(len(document["citations"]), len(document["passages"]))
        first, second = document["citations"]
        self.assertEqual(first, {"doc_id": document["id"], "section": "Title", "line": 1})
        self.assertEqual(second["doc_id"], document["id"])
        self.assertEqual(second["section"], "Part")
        self.assertEqual(second["line"], 5)

    def test_library_without_citation_fields_is_ingested_again(self):
        old = {"id": library.document_id("a.md"), "title": "Old", "path": "a.md", "passages": ["x"]}
        library.add(self.data_dir, old)
        self.assertTrue(library.ensure_citations(self.library_dir, self.data_dir))
        documents = library.list_all(self.data_dir)
        self.assertTrue(all("citations" in document for document in documents))

    def test_library_with_citation_fields_is_not_ingested_again(self):
        library.ingest(self.library_dir, self.data_dir)
        (self.library_dir / "new.md").write_text("# New", encoding="utf-8")
        self.assertFalse(library.ensure_citations(self.library_dir, self.data_dir))
        self.assertEqual(len(library.list_all(self.data_dir)), 1)

    def test_empty_library_is_not_ingested_again(self):
        self.assertFalse(library.ensure_citations(self.library_dir, self.data_dir))


class SearchCitationsTest(unittest.TestCase):
    def test_result_has_section_and_line(self):
        document = doc("a", "Fruit", ["pears", "apples are red"])
        document["citations"] = [
            {"doc_id": "a", "section": "Intro", "line": 1},
            {"doc_id": "a", "section": "Apples", "line": 12},
        ]
        [result] = search([document], "apples")
        self.assertEqual(result["section"], "Apples")
        self.assertEqual(result["line"], 12)

    def test_document_without_citations_still_gives_results(self):
        [result] = search([doc("a", "Fruit", ["apples"])], "apples")
        self.assertEqual(result["section"], "")
        self.assertIsNone(result["line"])


class SearchPageCitationsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def search_page(self, query):
        library.ingest(self.config.library_dir, self.config.data_dir)
        return self.app.dispatch(Request(path="/search", query={"q": query}, config=self.config)).body

    def test_result_shows_title_section_and_line(self):
        (self.config.library_dir / "a.md").write_text("# Fruit\n\n## Apples\napples are red", encoding="utf-8")
        self.assertIn("Fruit &gt; Fruit, line 1", self.search_page("apples"))

    def test_citation_is_escaped(self):
        # 2 + 58 filler words, so the second passage (word 60) starts on the heading line 3.
        text = "# T\n" + "filler " * 58 + "\n## <b>Bold</b>\n" + "apples " * 30
        (self.config.library_dir / "a.md").write_text(text, encoding="utf-8")
        body = self.search_page("apples")
        self.assertIn("T &gt; &lt;b&gt;Bold&lt;/b&gt;, line 3", body)
        self.assertNotIn("<b>Bold</b>", body)

    def test_result_with_no_section_shows_title_and_line(self):
        (self.config.library_dir / "notes.txt").write_text("\napples", encoding="utf-8")
        self.assertIn("notes, line 2", self.search_page("apples"))


if __name__ == "__main__":
    unittest.main()
