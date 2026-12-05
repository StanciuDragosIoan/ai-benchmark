import asyncio
import random

import pytest
from solution import gather_limited


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 20))


class Tracker:
    def __init__(self):
        self.cur = 0
        self.max = 0
        self.started = 0
        self.cancelled = 0

    async def enter(self):
        self.cur += 1
        self.started += 1
        self.max = max(self.max, self.cur)

    def leave(self):
        self.cur -= 1


def test_order_and_limit():
    tr = Tracker()
    rnd = random.Random(1)
    delays = [rnd.uniform(0, 0.02) for _ in range(40)]

    async def f(i):
        await tr.enter()
        try:
            await asyncio.sleep(delays[i])
            return i * 2
        finally:
            tr.leave()

    out = run(gather_limited(f, range(40), limit=5))
    assert out == [i * 2 for i in range(40)]
    assert tr.max == 5


def test_limit_one_is_sequential():
    tr = Tracker()

    async def f(i):
        await tr.enter()
        try:
            await asyncio.sleep(0.001)
            return i
        finally:
            tr.leave()

    assert run(gather_limited(f, iter([3, 1, 2]), limit=1)) == [3, 1, 2]
    assert tr.max == 1


def test_bad_limit():
    async def f(i):
        return i

    with pytest.raises(ValueError):
        run(gather_limited(f, [1], limit=0))


def test_empty():
    async def f(i):
        return i

    assert run(gather_limited(f, [], limit=3)) == []


def test_retries_succeed():
    calls = {}

    async def f(i):
        calls[i] = calls.get(i, 0) + 1
        if i == 2 and calls[i] < 3:
            raise RuntimeError("flaky")
        return i

    assert run(gather_limited(f, [1, 2, 3], limit=2, retries=2)) == [1, 2, 3]
    assert calls == {1: 1, 2: 3, 3: 1}


def test_final_failure_is_returned():
    calls = {"n": 0}

    async def f(i):
        if i == "bad":
            calls["n"] += 1
            raise KeyError(f"boom{calls['n']}")
        return i

    out = run(gather_limited(f, ["a", "bad", "b"], limit=3, retries=1))
    assert out[0] == "a" and out[2] == "b"
    assert isinstance(out[1], KeyError)
    assert out[1].args == ("boom2",)
    assert calls["n"] == 2


def test_no_retry_by_default():
    calls = {"n": 0}

    async def f(i):
        calls["n"] += 1
        raise ValueError("x")

    out = run(gather_limited(f, [1], limit=1))
    assert isinstance(out[0], ValueError)
    assert calls["n"] == 1


def test_timeout_per_attempt():
    attempts = {}
    cancelled = []

    async def f(i):
        attempts[i] = attempts.get(i, 0) + 1
        try:
            if i == "slow" or (i == "once" and attempts[i] == 1):
                await asyncio.sleep(5)
            return i
        except asyncio.CancelledError:
            cancelled.append(i)
            raise

    loop_time = []

    async def main():
        t0 = asyncio.get_running_loop().time()
        r = await gather_limited(f, ["slow", "fast", "once"], limit=3, retries=1, timeout=0.1)
        loop_time.append(asyncio.get_running_loop().time() - t0)
        return r

    out = run(main())
    assert isinstance(out[0], TimeoutError)
    assert out[1] == "fast"
    assert out[2] == "once"
    assert attempts == {"slow": 2, "fast": 1, "once": 2}
    assert sorted(cancelled) == ["once", "slow", "slow"]
    assert loop_time[0] < 1.0


def test_retry_counts_against_limit():
    tr = Tracker()
    calls = {}

    async def f(i):
        await tr.enter()
        try:
            calls[i] = calls.get(i, 0) + 1
            await asyncio.sleep(0.005)
            if calls[i] == 1:
                raise RuntimeError
            return i
        finally:
            tr.leave()

    assert run(gather_limited(f, range(10), limit=3, retries=1)) == list(range(10))
    assert tr.max <= 3


def test_cancellation_propagates_and_cancels_children():
    tr = Tracker()

    async def f(i):
        await tr.enter()
        try:
            await asyncio.sleep(10)
        except asyncio.CancelledError:
            tr.cancelled += 1
            raise
        finally:
            tr.leave()

    async def main():
        task = asyncio.create_task(gather_limited(f, range(10), limit=4))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        await asyncio.sleep(0.05)

    run(main())
    assert tr.started == 4
    assert tr.cancelled == 4
    assert tr.cur == 0
