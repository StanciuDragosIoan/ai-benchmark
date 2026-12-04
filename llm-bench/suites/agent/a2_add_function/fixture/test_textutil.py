import unittest
from textutil import capitalize, reverse


class T(unittest.TestCase):
    def test_capitalize(self):
        self.assertEqual(capitalize("abc"), "Abc")

    def test_reverse(self):
        self.assertEqual(reverse("abc"), "cba")
