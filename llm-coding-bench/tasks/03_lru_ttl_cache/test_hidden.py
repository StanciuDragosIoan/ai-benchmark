import time

import pytest
from solution import LRUCache


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def test_bad_capacity():
    with pytest.raises(ValueError):
        LRUCache(0)


def test_basic_lru():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    assert c.get("a") == 1
    c.put("c", 3)  # evicts b
    assert "b" not in c
    assert c.get("b", "x") == "x"
    assert c.get("a") == 1 and c.get("c") == 3
    assert len(c) == 2


def test_update_refreshes_recency():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 10)
    c.put("c", 3)  # evicts b, not a
    assert c.get("a") == 10
    assert "b" not in c
    assert len(c) == 2


def test_contains_does_not_touch_recency():
    c = LRUCache(2)
    c.put("a", 1)
    c.put("b", 2)
    assert "a" in c
    c.put("c", 3)  # a is still LRU
    assert "a" not in c and "b" in c


def test_falsy_values_and_none():
    c = LRUCache(3)
    c.put("z", 0)
    c.put("n", None)
    assert c.get("z", "d") == 0
    assert c.get("n", "d") is None
    assert "n" in c
    assert len(c) == 2


def test_on_evict_only_for_capacity():
    ev = []
    clk = Clock()
    c = LRUCache(2, ttl=10, clock=clk, on_evict=lambda k, v: ev.append((k, v)))
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 3)  # overwrite: no callback
    assert c.delete("b") is True  # no callback
    c.put("b", 4)
    c.put("c", 5)  # evicts a (LRU)
    assert ev == [("a", 3)]
    clk.t += 10
    assert c.get("b") is None  # expired: no callback
    assert ev == [("a", 3)]


def test_ttl_expiry_boundary():
    clk = Clock()
    c = LRUCache(5, ttl=5, clock=clk)
    c.put("a", 1)
    clk.t += 4.999
    assert c.get("a") == 1
    clk.t += 0.001
    assert c.get("a") is None
    assert "a" not in c
    assert len(c) == 0
    assert c.delete("a") is False


def test_get_does_not_reset_ttl_but_put_does():
    clk = Clock()
    c = LRUCache(5, ttl=5, clock=clk)
    c.put("a", 1)
    clk.t += 3
    assert c.get("a") == 1
    clk.t += 3
    assert c.get("a") is None
    c.put("b", 1)
    clk.t += 3
    c.put("b", 2)
    clk.t += 3
    assert c.get("b") == 2


def test_expired_dropped_before_lru_eviction():
    ev = []
    clk = Clock()
    c = LRUCache(3, ttl=10, clock=clk, on_evict=lambda k, v: ev.append(k))
    c.put("old1", 1)
    c.put("old2", 2)
    clk.t += 6
    c.put("fresh", 3)
    clk.t += 5  # old1/old2 expired, fresh alive
    c.put("new1", 4)
    c.put("new2", 5)
    assert ev == []
    assert "fresh" in c and "new1" in c and "new2" in c
    assert len(c) == 3
    c.put("new3", 6)  # nothing expired now: evict LRU = fresh
    assert ev == ["fresh"]


def test_len_counts_only_live():
    clk = Clock()
    c = LRUCache(10, ttl=5, clock=clk)
    for i in range(4):
        c.put(i, i)
        clk.t += 2
    # stamps: 1000, 1002, 1004, 1006; now 1008 -> 0 and 1 expired (>= 5)
    assert len(c) == 2


def test_uses_injected_clock_not_time(monkeypatch):
    clk = Clock()
    c = LRUCache(2, ttl=1, clock=clk)
    c.put("a", 1)
    monkeypatch.setattr(time, "monotonic", lambda: 1e12)
    monkeypatch.setattr(time, "time", lambda: 1e12)
    assert c.get("a") == 1


def test_performance():
    c = LRUCache(50_000)
    start = time.perf_counter()
    for i in range(200_000):
        c.put(i, i)
        c.get(i - 10)
        (i - 25_000) in c
    elapsed = time.perf_counter() - start
    assert len(c) == 50_000
    assert c.get(199_999) == 199_999 and c.get(100) is None
    assert elapsed < 3.0, elapsed
