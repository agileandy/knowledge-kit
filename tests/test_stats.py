"""Card C10 stats: the Stats page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import stats


class WordTest(unittest.TestCase):
    def test_a_word_is_a_run_of_letters_or_digits(self):
        self.assertEqual(stats.words("Hello, world! C3PO is 42-ish; café_au_lait"),
                         ["Hello", "world", "C3PO", "is", "42", "ish", "café", "au", "lait"])

    def test_frequent_words_are_lower_case_without_common_words(self):
        top = stats.frequent_words(["The cat and the Cat", "a dog"], limit=20)
        self.assertEqual(top, [("cat", 2), ("dog", 1)])

    def test_frequent_words_has_the_limit(self):
        text = " ".join(f"w{i} " * (i + 1) for i in range(30))
        top = stats.frequent_words([text], limit=20)
        self.assertEqual(len(top), 20)
        self.assertEqual(top[0], ("w29", 30))


class StatsPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, name, text):
        (self.config.library_dir / name).write_text(text, encoding="utf-8")

    def get(self):
        return self.app.dispatch(Request(path="/stats", config=self.config))

    def body(self):
        return self.get().body.split("</nav>", 1)[1]

    def test_stats_is_in_the_menu(self):
        self.assertIn(("/stats", "Stats"), self.app.menu)

    def test_empty_library_shows_a_message(self):
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("The library is empty", response.body)

    def test_counts_documents_passages_and_words_in_the_document_text(self):
        self.write("long.md", "# Long\n" + "alpha " * 500)
        self.write("short.txt", "beta gamma")
        library.ingest(self.config.library_dir, self.config.data_dir)
        documents = library.list_all(self.config.data_dir)
        passages = sum(len(doc["passages"]) for doc in documents)
        self.assertGreater(passages, 2)
        body = self.body()
        self.assertIn('<td id="documents">2</td>', body)
        self.assertIn(f'<td id="passages">{passages}</td>', body)
        # 1 heading word + 500 + 2. Passages overlap, so their sum is larger.
        self.assertIn('<td id="words">503</td>', body)

    def test_average_words_in_a_passage(self):
        self.write("a.txt", "one two three four")
        self.write("b.txt", "five six")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.assertIn('<td id="average">3.0</td>', self.body())

    def test_ten_largest_documents_by_word_count(self):
        for i in range(12):
            self.write(f"doc{i:02}.md", f"# Doc {i:02}\n" + "word " * (i + 1))
        library.ingest(self.config.library_dir, self.config.data_dir)
        body = self.body()
        largest = body.split('id="largest"', 1)[1].split("</table>", 1)[0]
        self.assertNotIn("Doc 00", largest)
        self.assertNotIn("Doc 01", largest)
        self.assertLess(largest.index("Doc 11"), largest.index("Doc 10"))
        self.assertLess(largest.index("Doc 03"), largest.index("Doc 02"))
        self.assertIn("<td>14</td>", largest)

    def test_twenty_most_frequent_words_without_common_words(self):
        self.write("a.md", "the zebra and the zebra and the lion")
        library.ingest(self.config.library_dir, self.config.data_dir)
        frequent = self.body().split('id="frequent"', 1)[1].split("</table>", 1)[0]
        self.assertIn("<td>zebra</td><td>2</td>", frequent)
        self.assertIn("<td>lion</td><td>1</td>", frequent)
        self.assertNotIn("<td>the</td>", frequent)
        self.assertNotIn("<td>and</td>", frequent)

    def test_page_escapes_titles_and_words(self):
        self.write("x.md", "# Bad <script>x</script>\ntext")
        library.ingest(self.config.library_dir, self.config.data_dir)
        body = self.body()
        self.assertNotIn("<script>", body)
        self.assertIn("Bad &lt;script&gt;", body)

    def test_missing_file_shows_an_error_and_the_page_still_works(self):
        self.write("keep.md", "kept words here")
        self.write("gone.md", "# Gone\nlost")
        library.ingest(self.config.library_dir, self.config.data_dir)
        (self.config.library_dir / "gone.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("gone.md", response.body)
        self.assertIn('<td id="words">3</td>', response.body)

    def test_path_outside_the_library_folder_is_not_read(self):
        (Path(self.tmp.name) / "secret.md").write_text("topsecret " * 50, encoding="utf-8")
        library.add(self.config.data_dir, {"id": "bad", "title": "Bad", "path": "../secret.md", "passages": []})
        body = self.body()
        self.assertNotIn("topsecret", body)
        self.assertIn('class="error"', body)

    def test_removed_document_is_not_counted(self):
        self.write("a.md", "apple apple")
        self.write("b.md", "banana")
        library.ingest(self.config.library_dir, self.config.data_dir)
        library.remove(self.config.data_dir, library.document_id("a.md"))
        body = self.body()
        self.assertIn('<td id="documents">1</td>', body)
        self.assertNotIn("apple", body)


if __name__ == "__main__":
    unittest.main()
