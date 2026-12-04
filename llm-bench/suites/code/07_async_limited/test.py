import asyncio
import unittest
from solution import run_limited


class T(unittest.TestCase):
    def test_limit_and_order(self):
        live = {"now": 0, "max": 0}

        def make(i):
            async def f():
                live["now"] += 1
                live["max"] = max(live["max"], live["now"])
                await asyncio.sleep(0.02 * (6 - i) / 6)
                live["now"] -= 1
                return i
            return f

        r = asyncio.run(run_limited([make(i) for i in range(6)], 3))
        self.assertEqual(r, list(range(6)))
        self.assertEqual(live["max"], 3)

    def test_exception(self):
        async def bad():
            raise KeyError("x")

        async def good():
            return 1

        with self.assertRaises(KeyError):
            asyncio.run(run_limited([good, bad, good], 2))

    def test_edge(self):
        self.assertEqual(asyncio.run(run_limited([], 2)), [])
        with self.assertRaises(ValueError):
            asyncio.run(run_limited([], 0))


if __name__ == "__main__":
    unittest.main()
