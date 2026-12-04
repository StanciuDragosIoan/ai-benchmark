import unittest
from kvstore import Store


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


class T(unittest.TestCase):
    def test_set_get(self):
        s = Store(clock=Clock())
        s.set("a", 1)
        self.assertEqual(s.get("a"), 1)
        self.assertIsNone(s.get("b"))

    def test_ttl(self):
        c = Clock()
        s = Store(clock=c)
        s.set("a", 1, ttl=5)
        c.t = 4.9
        self.assertEqual(s.get("a"), 1)
        c.t = 5
        self.assertIsNone(s.get("a"))

    def test_keys(self):
        s = Store(clock=Clock())
        for k in ("b2", "a1", "b1"):
            s.set(k, 0)
        self.assertEqual(s.keys("b"), ["b1", "b2"])
