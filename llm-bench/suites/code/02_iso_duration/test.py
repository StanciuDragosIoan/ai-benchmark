import unittest
from solution import parse_duration as p


class T(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(p("PT90S"), 90)
        self.assertEqual(p("P1DT2H30M5S"), 95405)
        self.assertEqual(p("P2W"), 1209600)
        self.assertEqual(p("PT0S"), 0)
        self.assertEqual(p("P1D"), 86400)
        self.assertEqual(p("PT1H"), 3600)
        self.assertEqual(p("P1W2D"), 9 * 86400)

    def test_bad(self):
        for s in ("", "P", "PT", "P1DT", "P1Y", "P1M", "PT5S1M", "pt5s", "PT1.5S", "1D", "PT5Sx", " PT5S", "P-1D"):
            with self.assertRaises(ValueError, msg=s):
                p(s)


if __name__ == "__main__":
    unittest.main()
