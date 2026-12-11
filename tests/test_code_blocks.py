"""Card C50 code-blocks: the Code blocks page. See BACKLOG.md."""

import tempfile
import unittest
from pathlib import Path

from kit.app import App, Request
from kit.config import Config
from kit.core import library
from kit.features import code_blocks


class FindBlocksTest(unittest.TestCase):
    def test_block_with_language(self):
        text = "Intro\n```python\nprint(1)\nx = 2\n```\nEnd\n"
        self.assertEqual(code_blocks.find_blocks(text), [("python", "print(1)\nx = 2")])

    def test_block_with_no_word_is_text(self):
        self.assertEqual(code_blocks.find_blocks("```\nplain\n```\n"), [("text", "plain")])

    def test_language_is_the_first_word_in_lower_case(self):
        self.assertEqual(code_blocks.find_blocks("```Bash extra\nls\n```"), [("bash", "ls")])

    def test_two_blocks_in_order(self):
        text = "```js\na()\n```\nmid\n```sql\nSELECT 1\n```\n"
        self.assertEqual(code_blocks.find_blocks(text), [("js", "a()"), ("sql", "SELECT 1")])

    def test_unclosed_block_is_not_a_block(self):
        self.assertEqual(code_blocks.find_blocks("```python\nprint(1)\n"), [])

    def test_inline_backticks_are_not_a_block(self):
        self.assertEqual(code_blocks.find_blocks("Use `x` and ``` inline ``` here.\n"), [])


class CodeBlocksPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.config = Config(data_dir=root / "data", library_dir=root / "library")
        self.config.library_dir.mkdir()
        (self.config.library_dir / "one.md").write_text(
            "# Gardens\n```python\nif a < b:\n    print('<b>hi</b>')\n```\n```\nraw note\n```\n",
            encoding="utf-8",
        )
        (self.config.library_dir / "two.md").write_text("# Notes\nNo code here.\n", encoding="utf-8")
        (self.config.library_dir / "three.md").write_text("# Apples\n```bash\nls -la\n```\n", encoding="utf-8")
        library.ingest(self.config.library_dir, self.config.data_dir)
        self.app = App()

    def tearDown(self):
        self.tmp.cleanup()

    def get(self):
        response = self.app.dispatch(Request(path="/code-blocks", query={}, config=self.config))
        return response, response.body.split("</nav>", 1)[1]

    def test_code_blocks_is_in_the_menu(self):
        self.assertIn(("/code-blocks", "Code blocks"), self.app.menu)

    def test_blocks_are_grouped_by_language_from_a_to_z(self):
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertLess(body.index("<h2>bash</h2>"), body.index("<h2>python</h2>"))
        self.assertLess(body.index("<h2>python</h2>"), body.index("<h2>text</h2>"))
        self.assertLess(body.index("<h2>bash</h2>"), body.index("ls -la"))
        self.assertLess(body.index("<h2>text</h2>"), body.index("raw note"))

    def test_each_block_shows_its_document_title(self):
        _, body = self.get()
        python_group = body[body.index("<h2>python</h2>"):body.index("<h2>text</h2>")]
        self.assertIn("Gardens", python_group)
        self.assertIn("Apples", body)
        self.assertNotIn("Notes", body)

    def test_code_is_escaped(self):
        _, body = self.get()
        self.assertNotIn("<b>hi</b>", body)
        self.assertIn("if a &lt; b:", body)
        self.assertIn("&lt;b&gt;hi&lt;/b&gt;", body)

    def test_removed_document_is_not_shown(self):
        library.remove(self.config.data_dir, library.document_id("one.md"))
        _, body = self.get()
        self.assertNotIn("raw note", body)
        self.assertIn("ls -la", body)

    def test_missing_file_shows_a_message_and_the_page_works(self):
        (self.config.library_dir / "three.md").unlink()
        response, body = self.get()
        self.assertEqual(response.status, 200)
        self.assertIn('class="error"', body)
        self.assertIn("raw note", body)

    def test_no_code_blocks_shows_a_message(self):
        library.remove(self.config.data_dir, library.document_id("one.md"))
        library.remove(self.config.data_dir, library.document_id("three.md"))
        _, body = self.get()
        self.assertIn("No code blocks", body)


if __name__ == "__main__":
    unittest.main()
