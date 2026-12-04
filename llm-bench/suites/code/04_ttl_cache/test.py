import unittest
from solution import TTLCache


class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class T(unittest.TestCase):
    def test_basic_and_expiry(self):
        c = Clock()
        x = TTLCache(2, 10, clock=c)
        x.put("a", 1)
        self.assertEqual(x.get("a"), 1)
        c.t = 9.9
        self.assertEqual(x.get("a"), 1)
        c.t = 10.0
        self.assertIsNone(x.get("a"))
        self.assertEqual(x.get("a", "d"), "d")

    def test_lru_eviction(self):
        c = Clock()
        x = TTLCache(2, 100, clock=c)
        x.put("a", 1)
        x.put("b", 2)
        x.get("a")
        x.put("c", 3)
        self.assertIsNone(x.get("b"))
        self.assertEqual(x.get("a"), 1)
        self.assertEqual(x.get("c"), 3)

    def test_expired_dropped_before_lru(self):
        c = Clock()
        x = TTLCache(2, 10, clock=c)
        x.put("a", 1)
        c.t = 5
        x.put("b", 2)
        x.get("a")
        c.t = 11  # a expired, b alive
        x.put("c", 3)
        self.assertEqual(x.get("b"), 2)
        self.assertEqual(x.get("c"), 3)

    def test_get_does_not_extend(self):
        c = Clock()
        x = TTLCache(2, 10, clock=c)
        x.put("a", 1)
        c.t = 8
        x.get("a")
        c.t = 11
        self.assertIsNone(x.get("a"))

    def test_put_renews_and_replaces(self):
        c = Clock()
        x = TTLCache(2, 10, clock=c)
        x.put("a", 1)
        c.t = 8
        x.put("a", 2)
        c.t = 15
        self.assertEqual(x.get("a"), 2)
        self.assertEqual(len(x), 1)

    def test_len_ignores_expired(self):
        c = Clock()
        x = TTLCache(5, 10, clock=c)
        x.put("a", 1)
        x.put("b", 2)
        c.t = 20
        self.assertEqual(len(x), 0)

    def test_bad_capacity(self):
        with self.assertRaises(ValueError):
            TTLCache(0, 1)


if __name__ == "__main__":
    unittest.main()
