import unittest
from textutil import word_count as w


class H(unittest.TestCase):
    def test_all(self):
        self.assertEqual(w("hello world"), 2)
        self.assertEqual(w("  a   b\tc\n d "), 4)
        self.assertEqual(w(""), 0)
        self.assertEqual(w("   "), 0)
        self.assertEqual(w("x"), 1)
