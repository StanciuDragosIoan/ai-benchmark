```python
from __future__ import annotations
from bisect import bisect_right


def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    if not queries:
        return []
    if not bookings:
        return [0] * len(queries)

    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()

    br = bisect_right
    st = starts
    en = ends
    return [br(st, q) - br(en, q) for q in queries]


def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    if not bookings:
        return (0, None)

    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()

    n = len(starts)
    j = 0
    best = 0
    best_time = None
    e = ends

    for i, t in enumerate(starts, 1):
        while j < n and e[j] <= t:
            j += 1
        active = i - j
        if active > best:
            best = active
            best_time = t

    return (best, best_time)
```