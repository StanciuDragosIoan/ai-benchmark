```python
from bisect import bisect_right


def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = [s for s, e in bookings]
    ends = [e for s, e in bookings]
    starts.sort()
    ends.sort()
    return [bisect_right(starts, t) - bisect_right(ends, t) for t in queries]


def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    events: list[tuple[int, int]] = []
    for s, e in bookings:
        if s < e:
            events.append((s, 1))
            events.append((e, -1))

    if not events:
        return (0, None)

    events.sort()

    max_count = 0
    max_time: int | None = None
    running = 0
    i = 0
    n = len(events)

    while i < n:
        t = events[i][0]
        delta = 0
        while i < n and events[i][0] == t:
            delta += events[i][1]
            i += 1
        running += delta
        if running > max_count:
            max_count = running
            max_time = t

    if max_count == 0:
        return (0, None)
    return (max_count, max_time)
```