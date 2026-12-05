import random
import time

from solution import count_active, max_overlap


def brute_count(bookings, queries):
    return [sum(1 for s, e in bookings if s <= q < e) for q in queries]


def brute_max(bookings):
    pts = sorted({s for s, e in bookings if s < e})
    best, best_t = 0, None
    for t in pts:
        c = sum(1 for s, e in bookings if s <= t < e)
        if c > best:
            best, best_t = c, t
    return best, best_t


def test_count_small():
    b = [(1, 5), (3, 7), (5, 6), (8, 8)]
    assert count_active(b, [0, 1, 3, 4, 5, 6, 7, 8]) == [0, 1, 2, 2, 2, 1, 0, 0]


def test_count_empty():
    assert count_active([], [1, 2]) == [0, 0]
    assert count_active([(1, 2)], []) == []


def test_max_small():
    assert max_overlap([(1, 5), (3, 7), (5, 6)]) == (2, 3)
    assert max_overlap([(1, 3), (3, 5)]) == (1, 1)
    assert max_overlap([(4, 4)]) == (0, None)
    assert max_overlap([]) == (0, None)
    assert max_overlap([(-5, 10), (-3, -1), (0, 2), (1, 3)]) == (3, 1)


def test_max_tie_takes_earliest():
    assert max_overlap([(10, 20), (12, 14), (1, 5), (2, 3)]) == (2, 2)


def test_random_against_brute():
    rnd = random.Random(7)
    for _ in range(200):
        n = rnd.randint(0, 25)
        b = []
        for _ in range(n):
            s = rnd.randint(-20, 20)
            b.append((s, s + rnd.randint(0, 10)))
        q = [rnd.randint(-25, 35) for _ in range(30)]
        assert count_active(b, q) == brute_count(b, q)
        assert max_overlap(b) == brute_max(b)


def _big(seed):
    rnd = random.Random(seed)
    b = []
    for _ in range(200_000):
        s = rnd.randint(-10**9, 10**9 - 1)
        b.append((s, min(10**9, s + rnd.randint(0, 10**7))))
    q = [rnd.randint(-10**9, 10**9) for _ in range(200_000)]
    return b, q


def test_count_performance():
    b, q = _big(1)
    t0 = time.perf_counter()
    out = count_active(b, q)
    elapsed = time.perf_counter() - t0
    assert len(out) == len(q)
    sample = list(range(0, len(q), 20_000))
    assert [out[i] for i in sample] == brute_count(b, [q[i] for i in sample])
    assert elapsed < 2.0, elapsed


def test_max_performance():
    b, _ = _big(2)
    b.extend([(5, 6)] * 1000)
    t0 = time.perf_counter()
    best, t = max_overlap(b)
    elapsed = time.perf_counter() - t0
    assert elapsed < 2.0, elapsed
    assert best >= 1000
    assert sum(1 for s, e in b if s <= t < e) == best
