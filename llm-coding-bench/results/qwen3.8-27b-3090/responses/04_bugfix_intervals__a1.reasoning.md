Let me analyze each function and its docstring to identify the bugs:

**`merge_intervals(intervals)`:**
- Docstring says: "intervals is any iterable of (start, end) pairs" - so it should accept any iterable, not just a list.
- "Returns a new list of (start, end) tuples" - should return tuples, not lists.
- "The input must not be modified." - but `intervals.sort()` modifies the input in place!
- "no two intervals overlapping or touching: (1, 3) and (3, 5) merge into (1, 5)" - touching intervals should merge. The current code uses `start < merged[-1][1]` which only merges overlapping but NOT touching intervals. It should be `start <= merged[-1][1]`.
- "Raises ValueError if any interval has start > end." - The check is done inside the loop after sorting, which is fine, but it should probably check all intervals before doing anything. Actually, the docstring just says it raises ValueError, so checking during iteration is fine. But wait - if we sort first and then check, we might modify the input before raising the error. Let me re-read: "The input must not be modified." So we should convert to a list first, then sort the copy.
- `merged[-1][1] = end` - should be `max(merged[-1][1], end)` to handle cases where a contained interval is processed.
- Returns `merged` which contains lists, but docstring says tuples.

Bugs in `merge_intervals`:
1. `intervals.sort()` modifies input - should convert to list first: `intervals = sorted(intervals)`
2. `start < merged[-1][1]` should be `start <= merged[-1][1]` (touching intervals should merge)
3. `merged[-1][1] = end` should be `merged[-1][1] = max(merged[-1][1], end)`
4. Returns lists instead of tuples - should convert to tuples at the end

**`total_covered(intervals)`:**
- Docstring says: "Total length covered by the union of the intervals."
- Current code: `sum(end - start for start, end in intervals)` - this just sums individual interval lengths without merging. If intervals overlap, this overcounts.
- Fix: should use `merge_intervals` first, then sum.

**`gaps(intervals, lo, hi)`:**
- Docstring says: "Return the sub-intervals of [lo, hi] not covered by any interval, as a sorted list of (start, end) tuples with start < end."
- "Intervals may extend beyond [lo, hi]."
- Current code iterates over merged intervals and tracks a cursor. Let me trace through:
  - `cursor = lo`
  - For each merged interval (start, end):
    - If `start > cursor`: append `(cursor, start)` - this is a gap
    - `cursor = end`
  - After loop: if `cursor < hi`: append `(cursor, hi)`

Wait, there's an issue. If an interval extends beyond [lo, hi], say interval is (0, 100) and [lo, hi] is [2, 8], then:
- cursor = 2
- start=0, end=100: start (0) > cursor (2)? No. cursor = 100.
- After loop: cursor (100) < hi (8)? No.
- Result: [] - correct!

Another case: interval is (5, 10), [lo, hi] is [0, 20]:
- cursor = 0
- start=5, end=10: start (5) > cursor (0)? Yes. Append (0, 5). cursor = 10.
- After loop: cursor (10) < hi (20)? Yes. Append (10, 20).
- Result: [(0, 5), (10, 20)] - correct!

Another case: interval is (-5, 3), [lo, hi] is [0, 10]:
- cursor = 0
- start=-5, end=3: start (-5) > cursor (0)? No. cursor = 3.
- After loop: cursor (3) < hi (10)? Yes. Append (3, 10).
- Result: [(3, 10)] - correct!

Hmm, but what about the "start < end" requirement? If cursor == start, we don't append (good). If cursor == hi, we don't append (good). So the conditions seem correct.

Wait, but what if an interval's end is less than cursor? Like intervals [(0, 5), (3, 4)] merged to [(0, 5)]. That's fine.

What about intervals that are entirely before lo? Like interval (-10, -5), [lo, hi] = [0, 10]:
- cursor = 0
- start=-10, end=-5: start (-10) > cursor (0)? No. cursor = -5.
- After loop: cursor (-5) < hi (10)? Yes. Append (-5, 10).

That's WRONG! The gap should be (0, 10), not (-5, 10). The issue is that cursor gets set to end even when end < lo.

So the fix is: `cursor = max(cursor, end)` instead of `cursor = end`.

Let me verify: interval (-10, -5), [lo, hi] = [0, 10]:
- cursor = 0
- start=-10, end=-5: start (-10) > cursor (0)? No. cursor = max(0, -5) = 0.
- After loop: cursor (0) < hi (10)? Yes. Append (0, 10).
- Result: [(0, 10)] - correct!

Another case: intervals [(0, 3), (7, 10)], [lo, hi] = [0, 10]:
- cursor = 0
- start=0, end=3: start (0) > cursor (0)? No. cursor = max(0, 3) = 3.
- start=7, end=10: start (7) > cursor (3)? Yes. Append (3, 7). cursor = max(3, 10) = 10.
- After loop: cursor (10) < hi (10)? No.
- Result: [(3, 7)] - correct!

So the bug in `gaps` is `cursor = end` should be `cursor = max(cursor, end)`.

Let me also double-check: the docstring says "start < end" for the result tuples. With the conditions `start > cursor` (strict) and `cursor < hi` (strict), we ensure start < end in both cases. Good.

Now let me write the corrected code:

```python
def merge_intervals(intervals):
    intervals = sorted(intervals)
    merged = []
    for start, end in intervals:
        if start > end:
            raise ValueError("bad interval")
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return [(s, e) for s, e in merged]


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

Wait, I need to double-check `merge_intervals` with the "touching" requirement. The docstring says "(1, 3) and (3, 5) merge into (1, 5)". So `start <= merged[-1][1]` is correct (when start equals the previous end, they touch and should merge).

Let me also verify the `total_covered` fix. If intervals are [(1, 3), (2, 5)]:
- merge_intervals gives [(1, 5)]
- total = 5 - 1 = 4. Correct (union is [1,5], length 4).

Without the fix: 3-1 + 5-2 = 2+3 = 5. Wrong.

Looks good. Let me finalize.