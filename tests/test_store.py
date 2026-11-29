import tempfile
import unittest
from pathlib import Path

from kit.core import store


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_dir = Path(self.tmp.name) / "data"

    def tearDown(self):
        self.tmp.cleanup()

    def test_missing_file_gives_the_default(self):
        self.assertEqual(store.load(self.data_dir, "notebook", {"entries": []}), {"entries": []})

    def test_saved_data_loads_again(self):
        store.save(self.data_dir, "tags", {"doc-1": ["rag", "search"]})
        self.assertEqual(store.load(self.data_dir, "tags", {}), {"doc-1": ["rag", "search"]})

    def test_save_makes_the_data_folder(self):
        store.save(self.data_dir, "tags", {})
        self.assertTrue((self.data_dir / "tags.json").is_file())

    def test_default_is_a_new_copy_each_time(self):
        default = {"entries": []}
        first = store.load(self.data_dir, "notebook", default)
        first["entries"].append("changed")
        self.assertEqual(store.load(self.data_dir, "notebook", default), {"entries": []})


if __name__ == "__main__":
    unittest.main()
