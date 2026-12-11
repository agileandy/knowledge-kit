"""Card C09 tags: group documents with tags. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library, store, tags


class NormaliseTest(unittest.TestCase):
    def test_lower_case(self):
        self.assertEqual(tags.normalise("Python"), "python")

    def test_spaces_become_hyphens(self):
        self.assertEqual(tags.normalise("Machine Learning"), "machine-learning")

    def test_outer_spaces_are_removed_and_inner_runs_give_one_hyphen(self):
        self.assertEqual(tags.normalise("  Deep   Work \t"), "deep-work")

    def test_empty_tag_raises_value_error(self):
        with self.assertRaises(ValueError):
            tags.normalise("   ")


class TagsTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "apple.md").write_text("# Apple <b>pie</b>\nA red fruit.", encoding="utf-8")
        (self.config.library_dir / "zebra.md").write_text("# Zebra\nStripes.", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.apple = library.document_id("apple.md")
        self.zebra = library.document_id("zebra.md")
        self.data_dir = self.config.data_dir

    def tearDown(self):
        self.tmp.cleanup()


class TagsCoreTest(TagsTestCase):
    def test_add_saves_the_normalised_tag_in_tags_json(self):
        self.assertEqual(tags.add(self.data_dir, self.apple, "Red Fruit"), "red-fruit")
        self.assertTrue((self.data_dir / "tags.json").is_file())
        self.assertEqual(tags.tags_of(self.data_dir, self.apple), ["red-fruit"])

    def test_add_the_same_tag_two_times_gives_one_tag(self):
        tags.add(self.data_dir, self.apple, "fruit")
        tags.add(self.data_dir, self.apple, "FRUIT")
        self.assertEqual(tags.tags_of(self.data_dir, self.apple), ["fruit"])

    def test_add_to_an_unknown_document_raises_key_error(self):
        with self.assertRaises(KeyError):
            tags.add(self.data_dir, "nope", "fruit")

    def test_remove_a_tag(self):
        tags.add(self.data_dir, self.apple, "fruit")
        tags.add(self.data_dir, self.apple, "red")
        self.assertTrue(tags.remove(self.data_dir, self.apple, "Fruit"))
        self.assertEqual(tags.tags_of(self.data_dir, self.apple), ["red"])

    def test_remove_a_tag_that_the_document_does_not_have_returns_false(self):
        self.assertFalse(tags.remove(self.data_dir, self.apple, "fruit"))

    def test_counts_give_each_tag_with_its_document_count(self):
        tags.add(self.data_dir, self.apple, "food")
        tags.add(self.data_dir, self.zebra, "food")
        tags.add(self.data_dir, self.zebra, "animal")
        self.assertEqual(tags.counts(self.data_dir), [("animal", 1), ("food", 2)])

    def test_documents_with_a_tag(self):
        tags.add(self.data_dir, self.apple, "food")
        tags.add(self.data_dir, self.zebra, "animal")
        self.assertEqual([doc["id"] for doc in tags.documents_with(self.data_dir, "Food")], [self.apple])

    def test_removed_document_is_hidden_but_its_tags_are_kept(self):
        tags.add(self.data_dir, self.apple, "food")
        library.remove(self.data_dir, self.apple)
        self.assertEqual(tags.counts(self.data_dir), [])
        self.assertEqual(tags.documents_with(self.data_dir, "food"), [])
        self.assertIn(self.apple, store.load(self.data_dir, "tags", {})["documents"])

    def test_tags_come_back_when_the_document_is_added_again(self):
        tags.add(self.data_dir, self.apple, "food")
        library.remove(self.data_dir, self.apple)
        library.ingest(self.config.library_dir, self.data_dir)
        self.assertEqual(tags.counts(self.data_dir), [("food", 1)])


class TagsPageTest(TagsTestCase):
    def setUp(self):
        super().setUp()
        self.app = App()

    def get(self, **query):
        return self.app.dispatch(Request(path="/tags", query=query, config=self.config))

    def post(self, **form):
        return self.app.dispatch(Request(method="POST", path="/tags", form=form, config=self.config))

    def test_tags_is_in_the_menu(self):
        self.assertIn(("/tags", "Tags"), self.app.menu)

    def test_page_has_a_form_to_add_a_tag_to_each_document(self):
        body = self.get().body
        self.assertIn('method="post"', body)
        self.assertIn(f'value="{self.apple}"', body)
        self.assertIn(f'value="{self.zebra}"', body)

    def test_post_add_adds_a_normalised_tag(self):
        response = self.post(action="add", doc=self.apple, tag="Red Fruit")
        self.assertEqual(response.status, 200)
        self.assertEqual(tags.tags_of(self.data_dir, self.apple), ["red-fruit"])
        self.assertIn("red-fruit", response.body)

    def test_post_remove_removes_the_tag(self):
        tags.add(self.data_dir, self.apple, "fruit")
        self.post(action="remove", doc=self.apple, tag="fruit")
        self.assertEqual(tags.tags_of(self.data_dir, self.apple), [])

    def test_empty_tag_shows_an_error_message(self):
        body = self.post(action="add", doc=self.apple, tag="  ").body
        self.assertIn('class="error"', body)
        self.assertEqual(tags.tags_of(self.data_dir, self.apple), [])

    def test_unknown_document_shows_an_error_message(self):
        body = self.post(action="add", doc="nope", tag="fruit").body
        self.assertIn('class="error"', body)
        self.assertIn("Document not found", body)

    def test_page_lists_each_tag_with_its_count_and_a_link(self):
        tags.add(self.data_dir, self.apple, "food")
        tags.add(self.data_dir, self.zebra, "food")
        body = self.get().body
        self.assertIn('href="/tags?tag=food"', body)
        self.assertIn("food</a> (2)", body)

    def test_click_on_a_tag_lists_its_documents(self):
        tags.add(self.data_dir, self.apple, "food")
        tags.add(self.data_dir, self.zebra, "animal")
        body = self.get(tag="food").body.split("</nav>", 1)[1]
        self.assertIn("Apple &lt;b&gt;pie&lt;/b&gt;", body)
        self.assertNotIn("Zebra", body)

    def test_unknown_tag_shows_a_message(self):
        self.assertIn("No documents have this tag", self.get(tag="nothing").body)

    def test_page_escapes_titles_and_tags(self):
        tags.add(self.data_dir, self.apple, "<script>")
        body = self.get().body
        self.assertNotIn("<b>pie</b>", body)
        self.assertNotIn("<script>", body.split("</nav>", 1)[1])
        self.assertIn("&lt;script&gt;", body)

    def test_page_does_not_show_tags_of_a_removed_document(self):
        tags.add(self.data_dir, self.apple, "secret-tag")
        library.remove(self.data_dir, self.apple)
        self.assertNotIn("secret-tag", self.get().body)
        self.assertNotIn("Apple", self.get(tag="secret-tag").body.split("</nav>", 1)[1])

    def test_empty_library_shows_a_message(self):
        library.remove(self.data_dir, self.apple)
        library.remove(self.data_dir, self.zebra)
        self.assertIn("The library is empty", self.get().body)


if __name__ == "__main__":
    unittest.main()
