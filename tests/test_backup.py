"""Card C23 backup. See BACKLOG.md."""

import re
import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import backup as core
from kit.features import backup as backup_page

NOON = datetime(2026, 12, 11, 12, 0, 0)
LATER = datetime(2026, 12, 11, 13, 30, 5)
NAME_PATTERN = re.compile(r"^kit-\d{8}-\d{6}(-\d+)?\.zip$")


class BackupTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data = self.root / "data"
        self.backups = self.root / "backups"
        self.data.mkdir()
        (self.data / "library.json").write_text('{"documents": []}', encoding="utf-8")
        (self.data / "tags.json").write_text('{"a": ["x"]}', encoding="utf-8")
        (self.data / "sub").mkdir()
        (self.data / "sub" / "deep.json").write_text("[1]", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def files(self, folder: Path) -> dict:
        return {
            path.relative_to(folder).as_posix(): path.read_text(encoding="utf-8")
            for path in sorted(folder.rglob("*"))
            if path.is_file()
        }


class BackupDirTest(BackupTestCase):
    def test_backups_folder_is_next_to_the_data_folder(self):
        self.assertEqual(core.backup_dir(self.data), self.backups)

    def test_default_data_folder_gives_backups(self):
        self.assertEqual(core.backup_dir(Path("data")), Path("backups"))


class CreateTest(BackupTestCase):
    def test_backup_has_the_timestamp_name(self):
        path = core.create(self.data, self.backups, now=NOON)
        self.assertEqual(path, self.backups / "kit-20261211-120000.zip")
        self.assertTrue(path.is_file())

    def test_backup_has_all_data_files(self):
        path = core.create(self.data, self.backups, now=NOON)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(sorted(archive.namelist()), ["library.json", "sub/deep.json", "tags.json"])
            self.assertEqual(archive.read("tags.json").decode("utf-8"), '{"a": ["x"]}')

    def test_missing_data_folder_gives_an_empty_backup(self):
        path = core.create(self.root / "nothing", self.backups, now=NOON)
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(archive.namelist(), [])

    def test_two_backups_in_the_same_second_do_not_overwrite(self):
        first = core.create(self.data, self.backups, now=NOON)
        second = core.create(self.data, self.backups, now=NOON)
        self.assertNotEqual(first, second)
        self.assertTrue(first.is_file())
        self.assertTrue(second.is_file())
        self.assertRegex(second.name, NAME_PATTERN)

    def test_no_temporary_file_is_left(self):
        core.create(self.data, self.backups, now=NOON)
        self.assertEqual([p.name for p in self.backups.iterdir()], ["kit-20261211-120000.zip"])


class ListTest(BackupTestCase):
    def test_missing_backups_folder_gives_no_backups(self):
        self.assertEqual(core.list_backups(self.backups), [])

    def test_backups_are_newest_first(self):
        core.create(self.data, self.backups, now=NOON)
        core.create(self.data, self.backups, now=LATER)
        core.create(self.data, self.backups, now=datetime(2025, 1, 2, 3, 4, 5))
        names = [item["name"] for item in core.list_backups(self.backups)]
        self.assertEqual(names, ["kit-20261211-133005.zip", "kit-20261211-120000.zip", "kit-20250102-030405.zip"])

    def test_second_backup_in_the_same_second_is_newer(self):
        first = core.create(self.data, self.backups, now=NOON)
        second = core.create(self.data, self.backups, now=NOON)
        names = [item["name"] for item in core.list_backups(self.backups)]
        self.assertEqual(names, [second.name, first.name])

    def test_other_files_are_not_listed(self):
        self.backups.mkdir()
        (self.backups / "notes.txt").write_text("x", encoding="utf-8")
        (self.backups / "kit-bad.zip").write_text("x", encoding="utf-8")
        core.create(self.data, self.backups, now=NOON)
        self.assertEqual([item["name"] for item in core.list_backups(self.backups)], ["kit-20261211-120000.zip"])

    def test_item_has_time_and_size(self):
        core.create(self.data, self.backups, now=NOON)
        item = core.list_backups(self.backups)[0]
        self.assertEqual(item["created"], NOON)
        self.assertGreater(item["size"], 0)


class RestoreTest(BackupTestCase):
    def test_restore_replaces_the_data_folder(self):
        before = self.files(self.data)
        name = core.create(self.data, self.backups, now=NOON).name
        (self.data / "tags.json").write_text("{}", encoding="utf-8")
        (self.data / "new.json").write_text("[]", encoding="utf-8")
        core.restore(self.data, self.backups, name, now=LATER)
        self.assertEqual(self.files(self.data), before)

    def test_restore_makes_a_backup_of_the_current_data_first(self):
        name = core.create(self.data, self.backups, now=NOON).name
        (self.data / "new.json").write_text("[]", encoding="utf-8")
        current = self.files(self.data)
        safety = core.restore(self.data, self.backups, name, now=LATER)
        self.assertEqual(safety, self.backups / "kit-20261211-133005.zip")
        with zipfile.ZipFile(safety) as archive:
            self.assertEqual(sorted(archive.namelist()), sorted(current))

    def test_restore_when_the_data_folder_is_missing(self):
        before = self.files(self.data)
        name = core.create(self.data, self.backups, now=NOON).name
        for path in sorted(self.data.rglob("*"), reverse=True):
            path.rmdir() if path.is_dir() else path.unlink()
        self.data.rmdir()
        core.restore(self.data, self.backups, name, now=LATER)
        self.assertEqual(self.files(self.data), before)

    def test_restore_leaves_no_temporary_folders(self):
        name = core.create(self.data, self.backups, now=NOON).name
        core.restore(self.data, self.backups, name, now=LATER)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ["backups", "data"])

    def test_unknown_backup_is_an_error_and_data_does_not_change(self):
        before = self.files(self.data)
        with self.assertRaises(core.BackupError):
            core.restore(self.data, self.backups, "kit-20990101-000000.zip", now=LATER)
        self.assertEqual(self.files(self.data), before)

    def test_name_with_a_path_is_an_error(self):
        core.create(self.data, self.backups, now=NOON)
        for name in ["../data/library.json", "/etc/passwd", "sub/kit-20261211-120000.zip", ""]:
            with self.subTest(name=name), self.assertRaises(core.BackupError):
                core.restore(self.data, self.backups, name, now=LATER)

    def test_damaged_zip_is_an_error_and_data_does_not_change(self):
        self.backups.mkdir()
        (self.backups / "kit-20261211-120000.zip").write_text("not a zip", encoding="utf-8")
        before = self.files(self.data)
        with self.assertRaises(core.BackupError):
            core.restore(self.data, self.backups, "kit-20261211-120000.zip", now=LATER)
        self.assertEqual(self.files(self.data), before)

    def test_zip_with_unsafe_paths_is_an_error_and_data_does_not_change(self):
        self.backups.mkdir()
        for index, member in enumerate(["../escape.json", "/abs.json"]):
            name = f"kit-20261211-12000{index}.zip"
            with zipfile.ZipFile(self.backups / name, "w") as archive:
                archive.writestr(member, "{}")
            before = self.files(self.data)
            with self.subTest(member=member), self.assertRaises(core.BackupError):
                core.restore(self.data, self.backups, name, now=LATER)
            self.assertEqual(self.files(self.data), before)
        self.assertFalse((self.root / "escape.json").exists())


class BackupPageTest(BackupTestCase):
    def setUp(self):
        super().setUp()
        self.config = Config(data_dir=self.data, library_dir=self.root / "library")
        self.app = App(features=[backup_page])

    def request(self, method="GET", **form):
        response = self.app.dispatch(Request(method=method, path="/backup", form=form, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_backup_is_in_the_menu(self):
        self.assertIn(("/backup", "Backup"), self.app.menu)

    def test_page_has_backup_now_and_no_backups(self):
        response, body = self.request()
        self.assertEqual(response.status, 200)
        self.assertIn("Backup now", body)
        self.assertIn("No backups", body)

    def test_backup_now_writes_a_zip_and_lists_it(self):
        response, body = self.request("POST", action="backup")
        self.assertEqual(response.status, 200)
        names = [item["name"] for item in core.list_backups(self.backups)]
        self.assertEqual(len(names), 1)
        self.assertRegex(names[0], NAME_PATTERN)
        self.assertIn(names[0], body)

    def test_page_lists_backups_newest_first(self):
        core.create(self.data, self.backups, now=NOON)
        core.create(self.data, self.backups, now=LATER)
        _, body = self.request()
        self.assertLess(body.index("kit-20261211-133005.zip"), body.index("kit-20261211-120000.zip"))

    def test_restore_asks_the_user_to_confirm(self):
        name = core.create(self.data, self.backups, now=NOON).name
        (self.data / "new.json").write_text("[]", encoding="utf-8")
        _, body = self.request("POST", action="restore", name=name)
        self.assertIn("Yes, restore", body)
        self.assertIn('name="confirm" value="yes"', body)
        self.assertTrue((self.data / "new.json").exists())
        self.assertEqual(len(core.list_backups(self.backups)), 1)

    def test_confirmed_restore_replaces_data_and_makes_a_backup_first(self):
        before = self.files(self.data)
        name = core.create(self.data, self.backups, now=NOON).name
        (self.data / "new.json").write_text("[]", encoding="utf-8")
        response, body = self.request("POST", action="restore", name=name, confirm="yes")
        self.assertEqual(response.status, 200)
        self.assertEqual(self.files(self.data), before)
        self.assertEqual(len(core.list_backups(self.backups)), 2)
        self.assertIn("Restored", body)

    def test_unknown_backup_shows_an_error(self):
        response, body = self.request("POST", action="restore", name="<b>kit.zip", confirm="yes")
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', body)
        self.assertNotIn("<b>", body)
        self.assertIn("&lt;b&gt;", body)

    def test_unknown_action_shows_the_page(self):
        response, body = self.request("POST", action="other")
        self.assertEqual(response.status, 200)
        self.assertIn("Backup now", body)


if __name__ == "__main__":
    unittest.main()
