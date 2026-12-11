"""Card C42 reading-time: the Reading time page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import reading_time


class MinutesTest(unittest.TestCase):
    def test_rounds_up_to_whole_minutes(self):
        self.assertEqual(reading_time.minutes(200), 1)
        self.assertEqual(reading_time.minutes(201), 2)
        self.assertEqual(reading_time.minutes(400), 2)
        self.assertEqual(reading_time.minutes(401), 3)

    def test_minimum_is_one_minute(self):
        self.assertEqual(reading_time.minutes(0), 1)
        self.assertEqual(reading_time.minutes(1), 1)

    def test_hours_and_minutes(self):
        self.assertEqual(reading_time.hours_and_minutes(5), "0 h 5 min")
        self.assertEqual(reading_time.hours_and_minutes(60), "1 h 0 min")
        self.assertEqual(reading_time.hours_and_minutes(125), "2 h 5 min")


class ReadingTimePageTest(unittest.TestCase):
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
        return self.app.dispatch(Request(path="/reading-time", config=self.config))

    def body(self):
        return self.get().body.split("</nav>", 1)[1]

    def test_reading_time_is_in_the_menu(self):
        self.assertIn(("/reading-time", "Reading time"), self.app.menu)

    def test_empty_library_shows_a_message(self):
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn("The library is empty", response.body)

    def test_each_document_shows_words_and_minutes_longest_first(self):
        self.write("short.md", "# Short\n" + "word " * 9)
        self.write("long.md", "# Long\n" + "word " * 449)
        self.write("mid.md", "# Mid\n" + "word " * 249)
        library.ingest(self.config.library_dir, self.config.data_dir)
        table = self.body().split('id="documents"', 1)[1].split("</table>", 1)[0]
        self.assertLess(table.index("Long"), table.index("Mid"))
        self.assertLess(table.index("Mid"), table.index("Short"))
        self.assertIn("<td>450</td><td>3 min</td>", table)
        self.assertIn("<td>250</td><td>2 min</td>", table)
        self.assertIn("<td>10</td><td>1 min</td>", table)

    def test_words_come_from_the_document_text_not_the_passages(self):
        self.write("long.md", "# Long\n" + "alpha " * 500)
        library.ingest(self.config.library_dir, self.config.data_dir)
        documents = library.list_all(self.config.data_dir)
        self.assertGreater(len(documents[0]["passages"]), 1)
        self.assertIn("<td>501</td><td>3 min</td>", self.body())

    def test_a_word_is_a_run_of_letters_or_digits(self):
        self.write("a.txt", "C3PO, 42-ish; café_au_lait!")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.assertIn("<td>6</td>", self.body())

    def test_total_reading_time_in_hours_and_minutes(self):
        for i in range(3):
            self.write(f"doc{i}.md", "word " * 4000)  # 20 minutes each
        self.write("small.md", "word")  # 1 minute
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.assertIn('<p id="total">Total reading time: 1 h 1 min</p>', self.body())

    def test_page_escapes_titles(self):
        self.write("x.md", "# Bad <script>x</script>\ntext")
        library.ingest(self.config.library_dir, self.config.data_dir)
        body = self.body()
        self.assertNotIn("<script>", body)
        self.assertIn("Bad &lt;script&gt;", body)

    def test_missing_file_shows_an_error_and_the_page_still_works(self):
        self.write("keep.md", "# Keep\nkept words here")
        self.write("gone.md", "# Gone\nlost")
        library.ingest(self.config.library_dir, self.config.data_dir)
        (self.config.library_dir / "gone.md").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("gone.md", response.body)
        self.assertIn("Keep", response.body)

    def test_path_outside_the_library_folder_is_not_read(self):
        (Path(self.tmp.name) / "secret.md").write_text("topsecret " * 50, encoding="utf-8")
        library.add(self.config.data_dir, {"id": "bad", "title": "Bad", "path": "../secret.md", "passages": []})
        body = self.body()
        self.assertNotIn("topsecret", body)
        self.assertNotIn("<td>50</td>", body)
        self.assertIn('class="error"', body)

    def test_removed_document_is_not_shown(self):
        self.write("a.md", "# Apple\napple")
        self.write("b.md", "# Banana\nbanana")
        library.ingest(self.config.library_dir, self.config.data_dir)
        library.remove(self.config.data_dir, library.document_id("a.md"))
        self.assertNotIn("Apple", self.body())


if __name__ == "__main__":
    unittest.main()
