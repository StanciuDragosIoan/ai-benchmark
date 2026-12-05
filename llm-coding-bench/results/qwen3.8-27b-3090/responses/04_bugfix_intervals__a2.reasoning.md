Let me analyze each function and its docstring to find the bugs.

**`merge_intervals(intervals)`:**
- Docstring says: "intervals is any iterable of (start, end) pairs" - so it shouldn't assume it's a list that can be sorted in place.
- "Returns a new list of (start, end) tuples sorted by start" - should return tuples, not lists.
- "with no two intervals overlapping or touching: (1, 3) and (3, 5) merge into (1, 5)" - touching intervals (where end of one == start of next) should also be merged. The current code only merges when `start < merged[-1][1]`, but it should be `start <= merged[-1][1]`.
- "The input must not be modified." - The current code does `intervals.sort()` which modifies the input. Should use `sorted(intervals)`.
- "Raises ValueError if any interval has start > end." - The check is done inside the loop after sorting, which is fine, but it should probably check before doing anything else. Actually, the check is there, just needs to be before the merge logic. Let me re-read... the check is there but it's after the sort. That's fine as long as it raises before modifying anything. But wait - the sort modifies the input! So we need to fix that first.
- The merged list uses `[start, end]` (lists) but should use `(start, end)` (tuples).
- When merging, `merged[-1][1] = end` should be `max(merged[-1][1], end)` to handle cases where the new interval is contained within the previous one.

Let me list the bugs:
1. `intervals.sort()` modifies input → should be `sorted(intervals)`
2. Only merges when `start < merged[-1][1]` → should be `start <= merged[-1][1]` (touching intervals)
3. `merged[-1][1] = end` → should be `max(merged[-1][1], end)` (contained intervals)
4. `merged.append([start, end])` → should be `merged.append((start, end))` (tuples)
5. The ValueError check should happen before any processing (or at least the input shouldn't be modified before the check). Actually, since we're using `sorted()`, the input isn't modified, so the check can stay in the loop. But it's better to validate first.

Wait, let me reconsider. If we do `sorted(intervals)`, the input isn't modified. Then we iterate and check. That's fine. But the docstring says "Raises ValueError if any interval has start > end" - it doesn't say when exactly. Let me keep it in the loop for simplicity, or do a pre-check. Either way works.

Actually, let me re-read: the check `if start > end: raise ValueError` is inside the loop. That's fine as long as we don't modify the input before checking. Since we'll use `sorted()`, the input isn't modified.

**`total_covered(intervals)`:**
- Docstring: "Total length covered by the union of the intervals."
- Current code: `sum(end - start for start, end in intervals)` - this just sums individual lengths without merging. If intervals overlap, this overcounts.
- Fix: should use `merge_intervals` first, then sum.

**`gaps(intervals, lo, hi)`:**
- Docstring: "Return the sub-intervals of [lo, hi] not covered by any interval, as a sorted list of (start, end) tuples with start < end. Intervals may extend beyond [lo, hi]."
- Current code iterates over `merge_intervals(intervals)` but doesn't clip to [lo, hi].
- Bug: `cursor = end` should be `cursor = max(cursor, end)` to handle the case where an interval ends before the cursor (though after merging this shouldn't happen since they're sorted and non-overlapping... actually after merging they're sorted by start and non-overlapping, so end should always be >= start > cursor... wait no. If intervals extend beyond [lo, hi], an interval could start before lo and end before lo. In that case, `start > cursor` would be false (start < lo = cursor), and then `cursor = end` would set cursor to something less than lo. That's a bug!
- Fix: `cursor = max(cursor, end)`
- Also, the gap check `if start > cursor` should probably be `if start > cursor` which is correct for finding gaps. But we also need to handle the case where the interval starts before lo. Let me think...
  - If an interval is (0, 2) and lo=5, hi=10: start=0, cursor=5. start > cursor? No (0 < 5). cursor = max(5, 2) = 5. Good.
  - If an interval is (3, 7) and lo=5, hi=10: start=3, cursor=5. start > cursor? No (3 < 5). cursor = max(5, 7) = 7. Good.
  - If an interval is (8, 12) and lo=5, hi=10: start=8, cursor=5. start > cursor? Yes (8 > 5). Append (5, 8). cursor = max(5, 12) = 12. Then cursor < hi? 12 < 10? No. Good.
  - If no intervals: cursor = lo = 5. cursor < hi? 5 < 10? Yes. Append (5, 10). Good.

So the fix for gaps is: `cursor = max(cursor, end)` instead of `cursor = end`.

Let me also check: should the gap condition be `start > cursor` or `start >= cursor`? If start == cursor, there's no gap (they're touching), so `start > cursor` is correct.

Now let me write the fixed code:

```python
def merge_intervals(intervals):
    intervals = sorted(intervals)
    merged = []
    for start, end in intervals:
        if start > end:
            raise ValueError("bad interval")
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def total_covered(intervals):
    return sum(end - start for start, end in merge_intervals(intervals))


def gaps(intervals, lo, hi):
    result = []
    cursor = lo
    for start, end in merge_intervals(intervals):
        if start > cursor:
            result.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < hi:
        result.append((cursor, hi))
    return result
```

Wait, I need to double-check the `total_covered` function. The docstring says "Total length covered by the union of the intervals." So it should merge first. Yes, that's the fix.

Let me also verify: in `merge_intervals`, after sorting, if we have intervals like (1,5) and (2,3), the second one is contained. With `start <= merged[-1][1]`: 2 <= 5, yes. Then `max(5, 3) = 5`. Good.

What about (1,3) and (3,5)? 3 <= 3, yes. max(3,5) = 5. Result: (1,5). Correct per docstring.

What about (1,3) and (4,5)? 4 <= 3? No. So we append (4,5). Result: [(1,3), (4,5)]. Correct, they don't touch.

I think this is correct. Let me finalize.