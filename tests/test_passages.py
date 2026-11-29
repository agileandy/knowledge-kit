"""Card C01 passages. These tests fail in the starting state. Make them pass at level 1."""

import unittest

from kit.core.passages import split_passages, split_with_citations


def words(count, start=0):
    return " ".join(f"w{number}" for number in range(start, start + count))


class SplitPassagesTest(unittest.TestCase):
    def test_short_text_is_one_passage(self):
        self.assertEqual(split_passages("one two three"), ["one two three"])

    def test_each_passage_has_a_maximum_of_size_words(self):
        passages = split_passages(words(500), size=200, overlap=40)
        self.assertTrue(all(len(passage.split()) <= 200 for passage in passages))

    def test_passages_overlap(self):
        passages = split_passages(words(10), size=4, overlap=1)
        self.assertEqual(passages, ["w0 w1 w2 w3", "w3 w4 w5 w6", "w6 w7 w8 w9"])

    def test_all_words_are_in_the_passages(self):
        passages = split_passages(words(25), size=10, overlap=3)
        self.assertEqual(passages[-1].split()[-1], "w24")

    def test_empty_text_gives_no_passages(self):
        self.assertEqual(split_passages(""), [])
        self.assertEqual(split_passages("   \n\t "), [])

    def test_overlap_must_be_less_than_size(self):
        with self.assertRaises(ValueError):
            split_passages("one two", size=5, overlap=5)


class CitationTest(unittest.TestCase):
    """Card C04 citations."""

    TEXT = "Intro words here\n# Setup\nline three\nline four\n## Tests\nline six words\n"

    def test_passages_keep_their_start_line_and_section(self):
        passages = split_with_citations(self.TEXT, size=4, overlap=0)
        self.assertEqual(
            [(p["line"], p["section"]) for p in passages],
            [(1, ""), (2, "Setup"), (4, "Setup"), (6, "Tests")],
        )

    def test_passage_text_is_the_same_as_split_passages(self):
        passages = split_with_citations(self.TEXT, size=4, overlap=1)
        self.assertEqual([p["text"] for p in passages], split_passages(self.TEXT, size=4, overlap=1))


if __name__ == "__main__":
    unittest.main()
