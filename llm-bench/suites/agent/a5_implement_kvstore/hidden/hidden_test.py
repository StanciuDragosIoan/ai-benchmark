import json
import unittest
from kvstore import Store


class Clock:
    t = 0.0

    def __call__(self):
        return self.t


class H(unittest.TestCase):
    def test_delete(self):
        c = Clock()
        s = Store(clock=c)
        s.set("a", 1)
        s.set("b", 2, ttl=1)
        self.assertTrue(s.delete("a"))
        self.assertFalse(s.delete("a"))
        c.t = 2
        self.assertFalse(s.delete("b"))

    def test_replace_resets_ttl(self):
        c = Clock()
        s = Store(clock=c)
        s.set("a", 1, ttl=1)
        s.set("a", 2)
        c.t = 100
        self.assertEqual(s.get("a"), 2)

    def test_keys_skip_expired(self):
        c = Clock()
        s = Store(clock=c)
        s.set("x1", 1, ttl=1)
        s.set("x2", 1)
        c.t = 1
        self.assertEqual(s.keys(), ["x2"])
        self.assertEqual(s.keys("y"), [])

    def test_roundtrip_keeps_remaining_ttl(self):
        c = Clock()
        s = Store(clock=c)
        s.set("a", {"n": [1, 2]}, ttl=10)
        s.set("b", "v")
        s.set("dead", 0, ttl=1)
        c.t = 4
        raw = s.dumps()
        self.assertIsInstance(json.loads(raw), (dict, list))
        c2 = Clock()
        s2 = Store.loads(raw, clock=c2)
        self.assertEqual(s2.get("a"), {"n": [1, 2]})
        self.assertEqual(s2.get("b"), "v")
        self.assertIsNone(s2.get("dead"))
        c2.t = 5.9
        self.assertEqual(s2.get("a"), {"n": [1, 2]})
        c2.t = 6
        self.assertIsNone(s2.get("a"))
