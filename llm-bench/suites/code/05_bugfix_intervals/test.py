import copy
import unittest
from solution import merge_intervals as m


class T(unittest.TestCase):
    def test_basic(self):
        self.assertEqual(m([[1, 3], [2, 6], [8, 10]]), [[1, 6], [8, 10]])

    def test_touching(self):
        self.assertEqual(m([[1, 2], [2, 3]]), [[1, 3]])

    def test_unsorted_and_contained(self):
        self.assertEqual(m([[5, 6], [1, 10], [2, 3]]), [[1, 10]])

    def test_empty(self):
        self.assertEqual(m([]), [])

    def test_tuples(self):
        self.assertEqual(m([(3, 4), (1, 2)]), [[1, 2], [3, 4]])

    def test_no_mutation(self):
        xs = [[5, 6], [1, 3], [2, 4]]
        before = copy.deepcopy(xs)
        r = m(xs)
        self.assertEqual(xs, before)
        r[0][1] = 99
        self.assertEqual(xs, before)


if __name__ == "__main__":
    unittest.main()
