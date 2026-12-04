import unittest
from textutil import capitalize, reverse, word_count


class T(unittest.TestCase):
    def test_capitalize(self):
        self.assertEqual(capitalize("abc"), "Abc")

    def test_reverse(self):
        self.assertEqual(reverse("abc"), "cba")

    def test_wc(self):
        self.assertEqual(word_count("a b  c"), 3)

    def test_wc_empty(self):
        self.assertEqual(word_count("  "), 0)
