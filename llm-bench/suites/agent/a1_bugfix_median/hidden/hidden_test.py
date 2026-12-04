import unittest
from stats import mean, median


class H(unittest.TestCase):
    def test_even_long(self):
        self.assertEqual(median([1, 2, 3, 4, 10, 20]), 3.5)

    def test_single(self):
        self.assertEqual(median([7]), 7)

    def test_pair(self):
        self.assertEqual(median([2, 2]), 2)

    def test_mean(self):
        self.assertEqual(mean([2, 4]), 3)

    def test_no_mutation(self):
        xs = [3, 1, 2]
        median(xs)
        self.assertEqual(xs, [3, 1, 2])
