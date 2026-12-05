```python
def merge_intervals(intervals):
    """Merge overlapping or touching closed intervals.

    `intervals` is any iterable of (start, end) pairs of numbers.
    Returns a new list of (start, end) tuples sorted by start, with no two
    intervals overlapping or touching: (1, 3) and (3, 5) merge into (1, 5).
    The input must not be modified.
    Raises ValueError if any interval has start > end.
    """
    raw = []
    for start, end in intervals:
        if start > end:
            raise ValueError("bad interval")
        raw.append((start, end))

    raw.sort()
    merged = []
    for start, end in raw:
        if merged and start <= merged[-1][1]:
            if end > merged[-1][1]:
                merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def total_covered(intervals):
    """Total length covered by the union of the intervals."""
    return sum(end - start for start, end in merge_intervals(intervals))


def gaps(intervals, lo, hi):
    """Return the sub-intervals of [lo, hi] not covered by any interval,
    as a sorted list of (start, end) tuples with start < end.
    Intervals may extend beyond [lo, hi]."""
    merged = merge_intervals(intervals)
    if lo >= hi:
        return []

    result = []
    cursor = lo
    for start, end in merged:
        if end <= cursor:
            continue

        if start > cursor:
            gap_end = min(start, hi)
            if cursor < gap_end:
                result.append((cursor, gap_end))
            cursor = gap_end
            if cursor >= hi:
                break

        if end > cursor:
            cursor = end
            if cursor >= hi:
                break

    if cursor < hi:
        result.append((cursor, hi))
    return result
```