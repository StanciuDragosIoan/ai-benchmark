import unittest
from solution import to_roman, from_roman


class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(to_roman(4), "IV")
        self.assertEqual(to_roman(1994), "MCMXCIV")
        self.assertEqual(to_roman(3999), "MMMCMXCIX")
        self.assertEqual(to_roman(1), "I")

    def test_roundtrip(self):
        for n in range(1, 4000):
            self.assertEqual(from_roman(to_roman(n)), n)

    def test_lower(self):
        self.assertEqual(from_roman("mcmxciv"), 1994)

    def test_bad_to(self):
        for bad in (0, 4000, -1, 3.5, "5"):
            with self.assertRaises(ValueError):
                to_roman(bad)

    def test_bad_from(self):
        for bad in ("", "IIII", "VX", "IC", "ABC", "MMMM", "IIX"):
            with self.assertRaises(ValueError):
                from_roman(bad)


if __name__ == "__main__":
    unittest.main()
