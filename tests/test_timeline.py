"""Card C47 timeline: the Timeline page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import timeline

PLAN = """# Plan <b>A</b>
Kick-off on 2026-03-01 with the team.
Review on 2025-12-24.
Bad date 2026-13-40 here.
Leap check 2023-02-29 is not real.
Both 2026-03-01 and 2026-03-01 on one line.
"""

LOG = """Log
Shipped on 2024-02-29 <script>x</script>.
"""


class DatesTest(unittest.TestCase):
    def test_dates_gives_date_and_line_in_document_order(self):
        self.assertEqual(
            timeline.dates("Start 2026-03-01.\nEnd 2025-12-24 here"),
            [("2026-03-01", "Start 2026-03-01."), ("2025-12-24", "End 2025-12-24 here")],
        )

    def test_a_date_that_is_not_real_is_not_found(self):
        self.assertEqual(timeline.dates("2026-13-40 and 2023-02-29 and 2026-04-31"), [])

    def test_a_leap_day_in_a_leap_year_is_found(self):
        self.assertEqual(timeline.dates("2024-02-29"), [("2024-02-29", "2024-02-29")])

    def test_digits_next_to_the_date_stop_a_match(self):
        self.assertEqual(timeline.dates("12026-03-01 and 2026-03-012"), [])

    def test_the_same_date_on_one_line_is_found_one_time(self):
        self.assertEqual(timeline.dates("2026-03-01 and 2026-03-01"), [("2026-03-01", "2026-03-01 and 2026-03-01")])

    def test_text_with_no_dates_gives_an_empty_list(self):
        self.assertEqual(timeline.dates("no dates here"), [])


class TimelinePageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "plan.md").write_text(PLAN, encoding="utf-8")
        (self.config.library_dir / "log.txt").write_text(LOG, encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        return self.app.dispatch(Request(path="/timeline", query={}, config=self.config))

    def test_timeline_is_in_the_menu(self):
        self.assertIn(("/timeline", "Timeline"), self.app.menu)

    def test_rows_are_oldest_first(self):
        body = self.get().body
        positions = [body.index(date) for date in ("2024-02-29", "2025-12-24", "2026-03-01")]
        self.assertEqual(positions, sorted(positions))

    def test_each_row_shows_date_title_and_line(self):
        body = self.get().body
        self.assertIn("Review on 2025-12-24.", body)
        self.assertIn("Kick-off on 2026-03-01 with the team.", body)
        titles = {doc["title"] for doc in library.list_all(self.config.data_dir)}
        for title in titles:
            self.assertIn(timeline.html.escape(title), body)

    def test_a_date_that_is_not_real_is_not_on_the_page(self):
        body = self.get().body
        self.assertNotIn("2026-13-40", body)
        self.assertNotIn("2023-02-29", body)

    def test_text_from_documents_is_escaped(self):
        body = self.get().body
        self.assertIn("&lt;script&gt;x&lt;/script&gt;", body)
        self.assertNotIn("<script>x</script>", body)

    def test_library_with_no_dates_shows_no_dates(self):
        library.remove(self.config.data_dir, library.document_id("plan.md"))
        library.remove(self.config.data_dir, library.document_id("log.txt"))
        self.assertIn("No dates", self.get().body)

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, library.document_id("log.txt"))
        self.assertNotIn("2024-02-29", self.get().body)

    def test_missing_file_shows_an_error_and_the_other_dates(self):
        (self.config.library_dir / "log.txt").unlink()
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', response.body)
        self.assertIn("2026-03-01", response.body)


if __name__ == "__main__":
    unittest.main()
