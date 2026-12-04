import unittest
from solution import summarize

LOG = [
    '2024-05-01T12:00:00Z ERROR auth user=bob msg="bad password"',
    "2024-05-01T12:00:01Z INFO web GET /",
    "2024-05-01T12:00:02Z WARN db slow query",
    "2024-05-01T12:00:03Z ERROR db timeout",
    "2024-05-01T12:00:04Z ERROR db timeout again",
    "garbage",
    "2024-05-01T12:00:05Z TRACE web nope",
    "2024-05-01T12:00:06Z ERROR",
    "2024-05-01T12:00:07Z DEBUG cache",
    "2024-05-01T12:00:08Z WARN cache",
    "2024-05-01T12:00:09Z WARN api",
    "2024-05-01T12:00:10Z WARN api x",
]


class T(unittest.TestCase):
    def test_counts(self):
        r = summarize(LOG)
        self.assertEqual(r["counts"], {"ERROR": 3, "INFO": 1, "WARN": 4, "DEBUG": 1})

    def test_top(self):
        r = summarize(LOG)
        self.assertEqual([tuple(x) for x in r["top_sources"]], [("db", 3), ("api", 2), ("auth", 1)])

    def test_empty(self):
        self.assertEqual(summarize([]), {"counts": {}, "top_sources": []})


if __name__ == "__main__":
    unittest.main()
