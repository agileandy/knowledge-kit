"""Card C14 today: one passage from the library each day. See BACKLOG.md."""

import datetime
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import today

DAY = datetime.date(2026, 12, 11)


class PickTest(unittest.TestCase):
    def setUp(self):
        self.items = [("doc", i) for i in range(100)]

    def test_same_day_gives_the_same_passage(self):
        self.assertEqual(today.pick(self.items, DAY), today.pick(self.items, DAY))

    def test_next_day_gives_a_different_passage(self):
        self.assertNotEqual(today.pick(self.items, DAY), today.pick(self.items, DAY + datetime.timedelta(days=1)))

    def test_days_in_a_row_do_not_walk_through_neighbouring_passages(self):
        days = [DAY + datetime.timedelta(days=n) for n in range(30)]
        picks = [today.pick(self.items, day)[1] for day in days]
        neighbours = sum(1 for a, b in zip(picks, picks[1:]) if abs(a - b) == 1)
        self.assertLess(neighbours, 5)

    def test_empty_list_gives_none(self):
        self.assertIsNone(today.pick([], DAY))


class TodayPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "apple.md").write_text(
            "# Apple <b>pie</b>\n" + "red <i>fruit</i> " * 100, encoding="utf-8"
        )
        (self.config.library_dir / "mango.md").write_text("# Mango\n" + "yellow fruit " * 100, encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self, day=DAY):
        with mock.patch.object(today, "current_date", return_value=day):
            return self.app.dispatch(Request(path="/today", query={}, config=self.config))

    def body(self, day=DAY):
        return self.get(day).body.split("</nav>", 1)[1]

    def test_today_is_in_the_menu(self):
        self.assertIn(("/today", "Today"), self.app.menu)

    def test_page_shows_one_passage_and_its_document_title(self):
        response = self.get()
        self.assertEqual(response.status, 200)
        doc, index = today.pick(today.all_passages(self.config.data_dir), DAY)
        self.assertIn(today.html.escape(doc["title"]), response.body)
        self.assertIn(today.html.escape(doc["passages"][index]), response.body)

    def test_page_is_the_same_all_day(self):
        self.assertEqual(self.body(), self.body())

    def test_page_escapes_document_text(self):
        body = "".join(self.body(DAY + datetime.timedelta(days=n)) for n in range(20))
        self.assertNotIn("<b>pie</b>", body)
        self.assertNotIn("<i>fruit</i>", body)

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, library.document_id("apple.md"))
        for n in range(10):
            self.assertNotIn("Apple", self.body(DAY + datetime.timedelta(days=n)))

    def test_empty_library_shows_a_message(self):
        library.remove(self.config.data_dir, library.document_id("apple.md"))
        library.remove(self.config.data_dir, library.document_id("mango.md"))
        self.assertIn("The library is empty", self.body())


if __name__ == "__main__":
    unittest.main()
