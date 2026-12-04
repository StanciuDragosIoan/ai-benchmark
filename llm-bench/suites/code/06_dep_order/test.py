import copy
import unittest
from solution import resolve


class T(unittest.TestCase):
    def test_order(self):
        self.assertEqual(resolve({"app": ["lib", "util"], "lib": ["core"], "util": ["core"]}), ["core", "lib", "util", "app"])

    def test_dep_only_nodes_and_alpha(self):
        self.assertEqual(resolve({"b": ["z"], "a": ["z"]}), ["z", "a", "b"])

    def test_empty(self):
        self.assertEqual(resolve({}), [])

    def test_cycle(self):
        with self.assertRaises(ValueError) as cm:
            resolve({"a": ["b"], "b": ["c"], "c": ["a"]})
        self.assertIn("cycle", str(cm.exception).lower())

    def test_self_cycle(self):
        with self.assertRaises(ValueError):
            resolve({"a": ["a"]})

    def test_duplicates_and_no_mutation(self):
        d = {"a": ["b", "b"], "b": []}
        before = copy.deepcopy(d)
        self.assertEqual(resolve(d), ["b", "a"])
        self.assertEqual(d, before)


if __name__ == "__main__":
    unittest.main()
