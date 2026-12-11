"""Card C18 saved-searches. See BACKLOG.md."""

import json
import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import saved_searches


class SavedSearchesCoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp.name) / "data"

    def tearDown(self):
        self.tmp.cleanup()

    def test_empty_when_no_file(self):
        self.assertEqual(saved_searches.all_searches(self.data_dir), [])

    def test_save_adds_a_search_and_returns_false_for_a_new_name(self):
        replaced = saved_searches.save(self.data_dir, "Fruit", "apples pears")
        self.assertFalse(replaced)
        self.assertEqual(saved_searches.all_searches(self.data_dir), [{"name": "Fruit", "query": "apples pears"}])

    def test_save_with_an_existing_name_replaces_the_query(self):
        saved_searches.save(self.data_dir, "Fruit", "apples")
        replaced = saved_searches.save(self.data_dir, "Fruit", "pears")
        self.assertTrue(replaced)
        self.assertEqual(saved_searches.all_searches(self.data_dir), [{"name": "Fruit", "query": "pears"}])

    def test_searches_are_in_name_order(self):
        saved_searches.save(self.data_dir, "veg", "carrots")
        saved_searches.save(self.data_dir, "Apples", "apples")
        saved_searches.save(self.data_dir, "fruit", "pears")
        names = [s["name"] for s in saved_searches.all_searches(self.data_dir)]
        self.assertEqual(names, ["Apples", "fruit", "veg"])

    def test_delete_removes_the_search(self):
        saved_searches.save(self.data_dir, "Fruit", "apples")
        saved_searches.save(self.data_dir, "Veg", "carrots")
        self.assertTrue(saved_searches.delete(self.data_dir, "Fruit"))
        self.assertEqual([s["name"] for s in saved_searches.all_searches(self.data_dir)], ["Veg"])

    def test_delete_of_an_unknown_name_returns_false(self):
        self.assertFalse(saved_searches.delete(self.data_dir, "Nothing"))

    def test_data_is_in_saved_searches_json(self):
        saved_searches.save(self.data_dir, "Fruit", "apples")
        data = json.loads((self.data_dir / "saved-searches.json").read_text(encoding="utf-8"))
        self.assertEqual(data, {"searches": [{"name": "Fruit", "query": "apples"}]})

    def test_search_url_encodes_the_query(self):
        self.assertEqual(saved_searches.search_url("apples & pears"), "/search?q=apples+%26+pears")


class SavedSearchesPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        return self.app.dispatch(Request(path="/saved-searches", config=self.config))

    def post(self, **form):
        return self.app.dispatch(Request(method="POST", path="/saved-searches", form=form, config=self.config))

    def test_page_is_in_the_menu(self):
        self.assertIn(("/saved-searches", "Saved searches"), self.app.menu)

    def test_empty_page_has_a_form_and_says_no_saved_searches(self):
        response = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('name="name"', response.body)
        self.assertIn('name="q"', response.body)
        self.assertIn("No saved searches", response.body)

    def test_save_shows_a_link_to_the_search_page(self):
        body = self.post(action="save", name="Fruit", q="apples pears").body
        self.assertIn('href="/search?q=apples+pears"', body)
        self.assertIn("Fruit", body)
        self.assertIn("Fruit", self.get().body)

    def test_save_with_an_existing_name_tells_the_user(self):
        self.post(action="save", name="Fruit", q="apples")
        body = self.post(action="save", name="Fruit", q="pears").body
        self.assertIn("replaced", body)
        self.assertIn('href="/search?q=pears"', body)
        self.assertNotIn('href="/search?q=apples"', body)

    def test_save_with_a_new_name_does_not_say_replaced(self):
        self.assertNotIn("replaced", self.post(action="save", name="Fruit", q="apples").body)

    def test_empty_name_or_query_shows_an_error_and_saves_nothing(self):
        self.assertIn('class="error"', self.post(action="save", name="  ", q="apples").body)
        self.assertIn('class="error"', self.post(action="save", name="Fruit", q=" ").body)
        self.assertEqual(saved_searches.all_searches(self.config.data_dir), [])

    def test_delete_removes_the_search(self):
        self.post(action="save", name="Fruit", q="apples")
        body = self.post(action="delete", name="Fruit").body
        self.assertNotIn('href="/search?q=apples"', body)
        self.assertIn("No saved searches", body)

    def test_delete_of_an_unknown_name_shows_an_error(self):
        self.assertIn('class="error"', self.post(action="delete", name="Nothing").body)

    def test_name_and_query_are_escaped(self):
        body = self.post(action="save", name="<b>Bold</b>", q='"><script>').body
        self.assertNotIn("<b>Bold</b>", body)
        self.assertNotIn("<script>", body)
        self.assertIn("&lt;b&gt;Bold&lt;/b&gt;", body)


if __name__ == "__main__":
    unittest.main()
