import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAKE_AGENT = [sys.executable, "-m", "kit.testing.fake_agent"]


def run_fake(args=(), stdin="", **env):
    return subprocess.run(
        FAKE_AGENT + list(args),
        input=stdin,
        capture_output=True,
        text=True,
        cwd=ROOT,
        env={**os.environ, **env},
        timeout=30,
    )


class FakeAgentTest(unittest.TestCase):
    def test_gives_the_default_reply(self):
        result = run_fake(["What is RAG?"])
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "This is a fake answer from the fake agent [1].")

    def test_gives_the_reply_from_the_environment(self):
        result = run_fake(["What is RAG?"], KIT_FAKE_REPLY="RAG finds passages [2].")
        self.assertEqual(result.stdout.strip(), "RAG finds passages [2].")

    def test_records_a_prompt_from_the_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "prompt.txt"
            run_fake(["Question one"], KIT_FAKE_LOG=str(log))
            self.assertEqual(log.read_text(encoding="utf-8"), "Question one")

    def test_records_a_prompt_from_standard_input(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "prompt.txt"
            run_fake(stdin="Question two", KIT_FAKE_LOG=str(log))
            self.assertEqual(log.read_text(encoding="utf-8"), "Question two")

    def test_can_fail_with_an_exit_code(self):
        result = run_fake(["Question"], KIT_FAKE_EXIT="3")
        self.assertEqual(result.returncode, 3)
        self.assertIn("fake agent failed", result.stderr)


if __name__ == "__main__":
    unittest.main()
