import unittest
from solution import wrap_text as w


class T(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(w("the quick brown fox", 10), ["the quick", "brown fox"])
        self.assertEqual(w("abcdefghij k", 4), ["abcd", "efgh", "ij k"])

    def test_exact_fit(self):
        self.assertEqual(w("ab cd", 5), ["ab cd"])
        self.assertEqual(w("ab cde", 5), ["ab", "cde"])

    def test_whitespace(self):
        self.assertEqual(w("  a \n b\t c ", 3), ["a b", "c"])
        self.assertEqual(w("", 5), [])
        self.assertEqual(w("   ", 5), [])

    def test_long_word_after_text(self):
        self.assertEqual(w("hi abcdefgh", 3), ["hi", "abc", "def", "gh"])

    def test_bad_width(self):
        with self.assertRaises(ValueError):
            w("a", 0)


if __name__ == "__main__":
    unittest.main()
