```python
from __future__ import annotations

from bisect import bisect_right


def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    if not queries:
        return []

    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append

    for s, e in bookings:
        if s < e:
            append_start(s)
            append_end(e)

    if not starts:
        return [0] * len(queries)

    starts.sort()
    ends.sort()

    br = bisect_right
    return [br(starts, t) - br(ends, t) for t in queries]


def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append

    for s, e in bookings:
        if s < e:
            append_start(s)
            append_end(e)

    if not starts:
        return (0, None)

    starts.sort()
    ends.sort()

    n = len(starts)
    i = 0
    j = 0
    active = 0
    best = 0
    best_time = None

    while i < n:
        ns = starts[i]
        ne = ends[j]

        if ns < ne:
            t = ns
            old_i = i
            while i < n and starts[i] == t:
                i += 1
            active += i - old_i

            if active > best:
                best = active
                best_time = t

        elif ns > ne:
            t = ne
            old_j = j
            while j < n and ends[j] == t:
                j += 1
            active -= j - old_j

        else:
            t = ns

            old_j = j
            while j < n and ends[j] == t:
                j += 1
            active -= j - old_j

            old_i = i
            while i < n and starts[i] == t:
                i += 1
            active += i - old_i

            if active > best:
                best = active
                best_time = t

    return (best, best_time)
```