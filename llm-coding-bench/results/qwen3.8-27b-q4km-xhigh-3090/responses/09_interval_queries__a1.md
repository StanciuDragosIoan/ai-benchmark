```python
from __future__ import annotations

from bisect import bisect_left, bisect_right


def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append

    for start, end in bookings:
        if start < end:
            append_start(start)
            append_end(end)

    if not starts:
        return [0] * len(queries)

    starts.sort()
    ends.sort()

    br = bisect_right
    bl = bisect_left
    return [br(starts, t) - bl(ends, t) for t in queries]


def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append

    for start, end in bookings:
        if start < end:
            append_start(start)
            append_end(end)

    n = len(starts)
    if n == 0:
        return (0, None)

    starts.sort()
    ends.sort()

    i = 0
    j = 0
    active = 0
    best = 0
    best_time = None
    INF = float("inf")
    st = starts
    en = ends

    while i < n or j < n:
        x = st[i] if i < n else INF
        y = en[j] if j < n else INF
        if y < x:
            x = y

        i0 = i
        while i < n and st[i] == x:
            i += 1

        j0 = j
        while j < n and en[j] == x:
            j += 1

        active += (i - i0) - (j - j0)

        if active > best:
            best = active
            best_time = x

    return (best, best_time)
```