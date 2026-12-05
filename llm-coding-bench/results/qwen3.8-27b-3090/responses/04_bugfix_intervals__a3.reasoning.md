Let me analyze each function and its docstring to find the bugs.

**`merge_intervals(intervals)`:**
- Docstring says: "intervals is any iterable of (start, end) pairs" - but the code calls `intervals.sort()` which modifies the input. The docstring says "The input must not be modified." So we need to convert to a list first and sort that.
- Docstring says: "Returns a new list of (start, end) tuples" - but the code returns lists `[start, end]`, not tuples.
- Docstring says: "with no two intervals overlapping or touching: (1, 3) and (3, 5) merge into (1, 5)" - The condition `start < merged[-1][1]` only merges overlapping intervals but NOT touching ones. It should be `start <= merged[-1][1]` to also merge touching intervals.
- Docstring says: "Raises ValueError if any interval has start > end." - The check is done inside the loop after sorting, which is fine, but let me check... actually the check is there, just needs to be correct.
- The `merged[-1][1] = end` should be `max(merged[-1][1], end)` to handle cases where a new interval is contained within the current merged interval.

Let me re-examine:
1. `intervals.sort()` modifies input → should be `sorted(intervals)`
2. Returns lists instead of tuples → should return tuples
3. `start < merged[-1][1]` should be `start <= merged[-1][1]` (touching intervals should merge)
4. `merged[-1][1] = end` should be `merged[-1][1] = max(merged[-1][1], end)` (to handle contained intervals)

**`total_covered(intervals)`:**
- Docstring says: "Total length covered by the union of the intervals."
- The code just sums `end - start` for each interval without merging. This is wrong because overlapping intervals would be counted twice.
- Fix: should use `merge_intervals` first, then sum.

**`gaps(intervals, lo, hi)`:**
- Docstring says: "Return the sub-intervals of [lo, hi] not covered by any interval, as a sorted list of (start, end) tuples with start < end. Intervals may extend beyond [lo, hi]."
- The code iterates over merged intervals but doesn't clip them to [lo, hi]. If an interval extends beyond [lo, hi], the cursor could go past `hi`, and the final check `if cursor < hi` would miss the gap.
- Actually, let me think more carefully. If an interval is (0, 100) and [lo, hi] is [10, 20], then:
  - cursor = 10
  - start=0, end=100: start (0) > cursor (10)? No. cursor = 100.
  - cursor (100) < hi (20)? No.
  - Result: [] — which is correct! The gap is empty.

- What if interval is (0, 15) and [lo, hi] is [10, 20]?
  - cursor = 10
  - start=0, end=15: start (0) > cursor (10)? No. cursor = 15.
  - cursor (15) < hi (20)? Yes. Append (15, 20).
  - Result: [(15, 20)] — correct!

- What if interval is (15, 25) and [lo, hi] is [10, 20]?
  - cursor = 10
  - start=15, end=25: start (15) > cursor (10)? Yes. Append (10, 15). cursor = 25.
  - cursor (25) < hi (20)? No.
  - Result: [(10, 15)] — correct!

- What if interval is (5, 12) and [lo, hi] is [10, 20]?
  - cursor = 10
  - start=5, end=12: start (5) > cursor (10)? No. cursor = 12.
  - cursor (12) < hi (20)? Yes. Append (12, 20).
  - Result: [(12, 20)] — correct!

- What about intervals that are entirely outside [lo, hi]? E.g., interval (0, 5) and [lo, hi] is [10, 20]:
  - cursor = 10
  - start=0, end=5: start (0) > cursor (10)? No. cursor = 5.
  - cursor (5) < hi (20)? Yes. Append (5, 20).
  - Result: [(5, 20)] — WRONG! Should be [(10, 20)].

So the bug is that when an interval ends before `cursor`, the cursor gets set backwards. We need to handle this: `cursor = max(cursor, end)`.

Wait, let me re-check. If interval is (0, 5) and cursor is 10:
- start (0) > cursor (10)? No.
- cursor = end = 5. Now cursor is 5, which is less than lo=10.
- Then if cursor < hi: append (5, 20). But this is wrong because we only care about [10, 20].

So the fix is: `cursor = max(cursor, end)` to prevent cursor from going backwards.

Let me also check: what if interval is (0, 5) and [lo, hi] is [10, 20]?
- With fix: cursor = max(10, 5) = 10. Then cursor (10) < hi (20)? Yes. Append (10, 20). Correct!

What about interval (15, 25) and [lo, hi] is [10, 20]?
- cursor = 10
- start=15 > cursor=10? Yes. Append (10, 15). cursor = max(10, 25) = 25.
- cursor (25) < hi (20)? No.
- Result: [(10, 15)] — correct!

What about interval (5, 12) and [lo, hi] is [10, 20]?
- cursor = 10
- start=5 > cursor=10? No. cursor = max(10, 12) = 12.
- cursor (12) < hi (20)? Yes. Append (12, 20).
- Result: [(12, 20)] — correct!

Good, the fix for `gaps` is `cursor = max(cursor, end)`.

Now let me also double-check the `merge_intervals` fix with the "touching" requirement:
- (1, 3) and (3, 5): sorted → [(1,3), (3,5)]
  - First: merged = [[1, 3]]
  - Second: start=3, merged[-1][1]=3. 3 <= 3? Yes. merged[-1][1] = max(3, 5) = 5. merged = [[1, 5]]
  - Return [(1, 5)] ✓

- (1, 2) and (4, 5): sorted → [(1,2), (4,5)]
  - First: merged = [[1, 2]]
  - Second: start=4, merged[-1][1]=2. 4 <= 2? No. Append [4, 5]. merged = [[1, 2], [4, 5]]
  - Return [(1, 2), (4, 5)] ✓

- (1, 5) and (2, 3): sorted → [(1,5), (2,3)]
  - First: merged = [[1, 5]]
  - Second: start=2, merged[-1][1]=5. 2 <= 5? Yes. merged[-1][1] = max(5, 3) = 5. merged = [[1, 5]]
  - Return [(1, 5)] ✓

Now let me write the complete fixed module.