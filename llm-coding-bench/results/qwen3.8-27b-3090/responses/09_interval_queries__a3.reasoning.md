Let me analyze the problem:

1. `count_active(bookings, queries)`: For each query time, count how many bookings cover it. A booking `(start, end)` covers time `t` when `start <= t < end`.

2. `max_overlap(bookings)`: Find the maximum number of bookings covering a single time, and the earliest time at which that maximum is reached.

Constraints: up to 200,000 bookings and 200,000 queries, times between -10^9 and 10^9. Must finish in under 2 seconds in CPython.

**Approach for `count_active`:**

For each query time `t`, we need to count bookings where `start <= t < end`.

This is equivalent to: count of bookings with `start <= t` minus count of bookings with `end <= t`.

So:
- Sort all starts
- Sort all ends
- For each query `t`: `bisect_right(starts, t) - bisect_right(ends, t)`

Wait, let me think more carefully. A booking `(start, end)` covers `t` when `start <= t` AND `t < end`, i.e., `start <= t` AND `end > t`.

Count = (number of bookings with `start <= t`) - (number of bookings with `end <= t`)

Because: bookings with `start <= t` includes those with `end <= t` (which don't cover t) and those with `end > t` (which do cover t).

So: count = `bisect_right(starts, t) - bisect_right(ends, t)`

This is O(n log n + q log n) which should be fast enough.

**Approach for `max_overlap`:**

We need to find the maximum number of overlapping bookings and the earliest time where this maximum occurs.

We can use a sweep line approach:
- Create events: for each booking `(start, end)`, add event `(start, +1)` and `(end, -1)`.
- Sort events by time. For events at the same time, we need to process `-1` events before `+1` events? No wait...

Actually, let me think about this more carefully. A booking `(start, end)` is active at time `t` when `start <= t < end`.

So at time `start`, the booking becomes active. At time `end`, the booking becomes inactive.

For the sweep line:
- At time `start`: +1 (booking starts)
- At time `end`: -1 (booking ends)

When we process events at the same time, we should process the -1 events first (bookings ending) before +1 events (bookings starting). Wait, no. Let me think again.

At time `t`, a booking `(start, end)` is active if `start <= t < end`. So:
- At time `start`, the booking IS active (since `start <= start`).
- At time `end`, the booking is NOT active (since `end < end` is false).

So the booking becomes active at `start` and becomes inactive at `end`.

For the sweep line, if we process events in order:
- At time `t`, first process all -1 events (bookings ending at t), then process all +1 events (bookings starting at t).

Wait, that's wrong. Let me reconsider.

If a booking has `start = 5, end = 10`:
- It's active at t=5 (5 <= 5 < 10) ✓
- It's active at t=9 (5 <= 9 < 10) ✓
- It's NOT active at t=10 (5 <= 10 < 10 is false) ✗

So the booking is active from time 5 to time 9 (inclusive), or equivalently, it becomes active at time 5 and becomes inactive at time 10.

For the sweep line:
- At time 5: the booking starts (becomes active)
- At time 10: the booking ends (becomes inactive)

If two bookings are `(5, 10)` and `(10, 15)`:
- At time 10: first booking is NOT active, second booking IS active.
- So at time 10, the count should be 1 (only the second booking).

If we process events at time 10: we have a -1 (end of first) and a +1 (start of second).
- If we process -1 first: count goes from 1 to 0, then 0 to 1. Max is 1.
- If we process +1 first: count goes from 1 to 2, then 2 to 1. Max is 2. WRONG!

So we must process -1 events before +1 events at the same time.

Wait, but what about `(5, 10)` and `(5, 15)`?
- At time 5: both are active. Count should be 2.
- Events at time 5: +1 (start of first), +1 (start of second).
- Processing: 0 -> 1 -> 2. Max is 2. Correct.

What about `(5, 10)` and `(10, 15)`?
- At time 5: only first is active. Count = 1.
- At time 10: only second is active. Count = 1.
- Events at time 5: +1. Count: 0 -> 1.
- Events at time 10: -1 (end of first), +1 (start of second).
- Processing -1 first: 1 -> 0, then 0 -> 1. Max is 1. Correct!

So the rule is: at the same time, process -1 events before +1 events.

Now, for the "earliest time" part: we need to track when the maximum is first reached.

Let me think about the sweep line more carefully:

Events: list of (time, delta) where delta is +1 or -1.
Sort by (time, delta) - since -1 < +1, sorting by (time, delta) will put -1 events before +1 events at the same time.

Then sweep through, tracking current count and max count.

But wait - the "earliest time at which that maximum is reached" - this means the earliest time `t` such that the number of active bookings at time `t` equals the maximum.

Let me trace through:
- We process events in order.
- After processing all events at a given time, the current count represents the number of active bookings at that time (and the next time until the next event).

Actually, let me reconsider. The count changes at event times. Between event times, the count is constant.

Let's say events are at times t1 < t2 < t3 < ...

After processing all events at t1, the count is the number of active bookings at time t1 (and for all times from t1 to just before t2).

Wait, I need to be more careful. Let's say we have booking (5, 10).
- Event at 5: +1
- Event at 10: -1

After processing event at 5: count = 1. This means from time 5 onwards (until the next event), 1 booking is active.
After processing event at 10: count = 0. This means from time 10 onwards, 0 bookings are active.

So the count after processing all events at time `t` represents the number of active bookings at time `t` and for all times until the next event time.

For the "earliest time" question: the maximum is first reached at the earliest event time where, after processing all events at that time, the count equals the maximum.

Wait, but what about the time between events? If the count is 3 from time 5 to time 10, the earliest time it's 3 is time 5.

So the algorithm is:
1. Create events: for each (start, end) where start < end, add (start, +1) and (end, -1).
   - If start == end, the booking covers nothing, so skip it.
2. Sort events by (time, delta). Since -1 < +1, this puts -1 before +1 at same time.
3. Sweep through events, tracking current count.
4. After processing all events at a given time, check if current count > max_count. If so, update max_count and record this time.

Wait, but I need to be careful. Let me re-examine.

If I have events sorted as: (5, +1), (10, -1), (10, +1)

Processing:
- At time 5: process +1. Count = 1. Max = 1, earliest = 5.
- At time 10: process -1, then +1. Count = 0, then 1. Max stays 1.

But what if I have: (5, +1), (5, +1), (10, -1), (10, +1)

Processing:
- At time 5: process +1, +1. Count = 2. Max = 2, earliest = 5.
- At time 10: process -1, +1. Count = 1, then 2. Max stays 2.

Hmm, but at time 10, after processing -1, count is 1, then after +1, count is 2. The count at time 10 is 2 (after all events at time 10 are processed). But the max was already 2 at time 5.

Actually wait - I need to reconsider. The count at time 10 after all events is 2. But the count at time 10 BEFORE the +1 event (i.e., just the -1 processed) is 1. The "true" count at time 10 is 2 (after all events at 10 are processed).

Hmm, but is that right? Let's say we have bookings (5, 10) and (10, 15).
- At time 10: booking (5,10) is NOT active (10 < 10 is false), booking (10,15) IS active (10 <= 10 < 15).
- So count at time 10 is 1.

Events: (5, +1), (10, -1), (10, +1)
- At time 5: count = 1.
- At time 10: process -1 (count=0), then +1 (count=1). Final count at time 10 is 1. ✓

Now bookings (5, 15) and (10, 20):
- At time 5: count = 1.
- At time 10: count = 2.
- At time 15: count = 1.
- At time 20: count = 0.

Events: (5, +1), (10, +1), (15, -1), (20, -1)
- At time 5: count = 1. Max = 1, earliest = 5.
- At time 10: count = 2. Max = 2, earliest = 10.
- At time 15: count = 1.
- At time 20: count = 0.

Correct!

Now what about bookings (5, 10) and (5, 15)?
- At time 5: count = 2.
- At time 10: count = 1.
- At time 15: count = 0.

Events: (5, +1), (5, +1), (10, -1), (15, -1)
- At time 5: count = 2. Max = 2, earliest = 5.
- At time 10: count = 1.
- At time 15: count = 0.

Correct!

So the algorithm for `max_overlap`:
1. Filter out zero-length bookings (start == end).
2. If no bookings remain, return (0, None).
3. Create events: (start, +1) and (end, -1) for each booking.
4. Sort by (time, delta) - this puts -1 before +1 at same time.
5. Sweep, tracking count. After processing all events at a time, check if count > max.

Wait, I need to be more careful about step 5. I should check the count AFTER processing all events at a given time, not after each individual event.

Let me re-examine: if I have events (10, -1) and (10, +1), and the count before time 10 is 1:
- After -1: count = 0
- After +1: count = 1

The "count at time 10" is 1 (after all events at 10). So I should check max after processing ALL events at a given time.

But wait, what if I have events (10, +1) and (10, +1), and count before is 0:
- After first +1: count = 1
- After second +1: count = 2

The "count at time 10" is 2. I should check max after all events at 10.

And what if I have (10, -1) and (10, +1), count before is 2:
- After -1: count = 1
- After +1: count = 2

The "count at time 10" is 2. Check max after all events.

OK so the algorithm is:
- Group events by time.
- For each time (in order), apply all deltas, then check if new count > max.

Actually, since I'm sorting by (time, delta), I can just iterate through and when the time changes, I check the max. Or I can group by time.

Let me think about efficiency. With 200,000 bookings, we have 400,000 events. Sorting is O(n log n) which is fine.

Let me code this up:

```python
from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = sorted(s for s, e in bookings)
    ends = sorted(e for s, e in bookings)
    return [bisect_right(starts, t) - bisect_right(ends, t) for t in queries]

def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    # Filter out zero-length bookings
    events = []
    for s, e in bookings:
        if s < e:
            events.append((s, 1))
            events.append((e, -1))
    
    if not events:
        return (0, None)
    
    events.sort()  # Sorts by (time, delta), -1 before +1 at same time
    
    max_count = 0
    earliest = None
    current = 0
    i = 0
    n = len(events)
    
    while i < n:
        t = events[i][0]
        # Process all events at time t
        while i < n and events[i][0] == t:
            current += events[i][1]
            i += 1
        if current > max_count:
            max_count = current
            earliest = t
    
    return (max_count, earliest)
```

Wait, let me double-check the sorting. In Python, tuples are compared element by element. So `(10, -1) < (10, 1)` because -1 < 1. So sorting by (time, delta) will put -1 events before +1 events at the same time. Good.

Let me verify with the example:
- Bookings: [(5, 10), (10, 15)]
- Events: [(5, 1), (10, -1), (10, 1)]
- Sorted: [(5, 1), (10, -1), (10, 1)]
- Sweep:
  - t=5: current = 0+1 = 1. max=1, earliest=5.
  - t=10: current = 1-1+1 = 1. max stays 1.
- Result: (1, 5). Correct!

Another example:
- Bookings: [(5, 15), (10, 20)]
- Events: [(5, 1), (15, -1), (10, 1), (20, -1)]
- Sorted: [(5, 1), (10, 1), (15, -1), (20, -1)]
- Sweep:
  - t=5: current = 1. max=1, earliest=5.
  - t=10: current = 2. max=2, earliest=10.
  - t=15: current = 1.
  - t=20: current = 0.
- Result: (2, 10). Correct!

Another example:
- Bookings: [(5, 10), (5, 15)]
- Events: [(5, 1), (10, -1), (5, 1), (15, -1)]
- Sorted: [(5, 1), (5, 1), (10, -1), (15, -1)]
- Sweep:
  - t=5: current = 2. max=2, earliest=5.
  - t=10: current = 1.
  - t=15: current = 0.
- Result: (2, 5). Correct!

Now let me think about edge cases:
- Empty bookings: count_active returns [0, 0, ...], max_overlap returns (0, None).
- All zero-length bookings: same as empty.
- Negative times: should work fine with sorting.

Let me also think about the `count_active` function with zero-length bookings. If start == end, then `bisect_right(starts, t)` will count it (since start <= t when start == end and t >= start), and `bisect_right(ends, t)` will also count it (since end <= t when end == start and t >= start). So the difference is 0. Good, zero-length bookings don't contribute.

Wait, what if t < start == end? Then `bisect_right(starts, t)` doesn't count it, and `bisect_right(ends, t)` doesn't count it. Difference is 0. Good.

What if start < t < end? `bisect_right(starts, t)` counts it (start <= t), `bisect_right(ends, t)` doesn't count it (end > t). Difference is 1. Good.

What if t == end? `bisect_right(starts, t)` counts it (start <= end = t), `bisect_right(ends, t)` counts it (end <= t). Difference is 0. Good.

What if t == start? `bisect_right(starts, t)` counts it (start <= t), `bisect_right(ends, t)` doesn't count it (end > start = t, assuming start < end). Difference is 1. Good.

Great, the logic is correct.

Now let me think about performance:
- `count_active`: O(n log n + q log n) for sorting and binary searches. With n, q up to 200,000, this is about 200,000 * 18 = 3.6 million operations. Should be well under 2 seconds.
- `max_overlap`: O(n log n) for sorting events. With 400,000 events, this is about 400,000 * 19 = 7.6 million operations. Should be fine.

Actually, let me reconsider the `count_active` implementation. Using a list comprehension with `bisect_right` called twice per query might be a bit slow for 200,000 queries. Let me think if there's a faster way.

Alternative: sort the queries, then use a two-pointer approach. But that changes the order of results. We'd need to map back.

Actually, the bisect approach should be fine. 200,000 * 2 * log2(200,000) ≈ 200,000 * 2 * 18 = 7.2 million comparisons. In CPython, bisect is implemented in C, so this should be fast.

Wait, actually `bisect_right` in CPython is implemented in C (it's in the `_bisect` module). So it should be very fast.

Let me also consider: should I use `bisect_right` or `bisect_left`?

For `count_active`:
- Count of bookings with `start <= t`: `bisect_right(starts, t)` gives the number of elements <= t. ✓
- Count of bookings with `end <= t`: `bisect_right(ends, t)` gives the number of elements <= t. ✓

Yes, `bisect_right` is correct.

Let me finalize the code:

```python
from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = sorted(s for s, e in bookings)
    ends = sorted(e for s, e in bookings)
    return [bisect_right(starts, t) - bisect_right(ends, t) for t in queries]

def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    events = []
    for s, e in bookings:
        if s < e:
            events.append((s, 1))
            events.append((e, -1))
    
    if not events:
        return (0, None)
    
    events.sort()
    
    max_count = 0
    earliest = None
    current = 0
    i = 0
    n = len(events)
    
    while i < n:
        t = events[i][0]
        while i < n and events[i][0] == t:
            current += events[i][1]
            i += 1
        if current > max_count:
            max_count = current
            earliest = t
    
    return (max_count, earliest)
```

Hmm, wait. Let me reconsider the performance of `max_overlap`. The inner while loop iterates through all events at the same time. In the worst case, all events could be at the same time (e.g., all bookings are (0, 1)). Then the inner loop runs 400,000 times for one time value. But that's still O(n) total across all iterations.

Actually, I realize I can simplify: since events are sorted by (time, delta), and I'm grouping by time, the total work is O(n) for the sweep. The sorting is O(n log n). Total: O(n log n). Good.

Let me also think about whether I should use a different data structure. For 200,000 bookings, creating a list of 400,000 tuples and sorting them should be fine in CPython.

One more thought: for `count_active`, I'm creating two sorted lists of 200,000 elements each. The sorting is O(n log n). Then for each of 200,000 queries, I do two binary searches, each O(log n). Total: O(n log n + q log n). This should be well within 2 seconds.

I think the solution is correct and efficient. Let me write the final version.

Actually, let me reconsider one thing about `max_overlap`. The problem says "the earliest time at which that maximum is reached." 

In my sweep, I check the count after processing all events at a given time. The count at time `t` (after all events) represents the number of active bookings at time `t`. Since I process times in increasing order, the first time I see the maximum is the earliest time.

But wait - could the maximum be reached at a time that's NOT an event time? No, because the count only changes at event times. Between event times, the count is constant. So the maximum is always achieved at some event time (or rather, in the interval starting at some event time).

Actually, more precisely: the count is constant on intervals between consecutive event times. The count at time `t` (where `t` is an event time) is the count after all events at `t` are processed. This is the count for the interval `[t, next_event_time)`.

So the "earliest time at which the maximum is reached" is the earliest event time `t` such that the count in the interval `[t, next_event_time)` equals the maximum.

In my algorithm, I check `if current > max_count` after processing all events at time `t`. This correctly identifies the earliest time.

But wait, what if the maximum is 0? That would mean no booking covers any time. In that case, I return (0, None). This is handled by the `if not events` check (all bookings are zero-length) or by the sweep never updating max_count (which can't happen if events is non-empty, since at least one +1 event will make current > 0).

Actually, if events is non-empty, there's at least one +1 event, so current will be at least 1 at some point. So max_count will be at least 1. Good.

Let me also handle the edge case where bookings is empty:
- `count_active([], [1, 2, 3])` → starts = [], ends = [], result = [0, 0, 0]. ✓
- `max_overlap([])` → events = [], return (0, None). ✓

I'm satisfied the solution is correct. Let me write the final version.

One more performance consideration: in `count_active`, I'm using a generator expression `sorted(s for s, e in bookings)`. This creates a generator and then sorts it. An alternative is `sorted(s for s, e in bookings)` vs `[s for s, e in bookings]` then sort. The generator approach should be fine since `sorted()` will materialize it anyway.

Actually, for performance, it might be slightly faster to do:
```python
starts = [s for s, e in bookings]
starts.sort()
ends = [e for s, e in bookings]
ends.sort()
```

This avoids the overhead of `sorted()` creating a new list from a generator. But the difference is negligible for 200,000 elements.

Let me go with the cleaner version. I'll use list comprehensions + sort for clarity and slight performance.

Final code:

```python
from bisect import bisect_right


def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = [s for s, _ in bookings]
    starts.sort()
    ends = [e for _, e in bookings]
    ends.sort()
    return [bisect_right(starts, t) - bisect_right(ends, t) for t in queries]


def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    events = []
    for s, e in bookings:
        if s < e:
            events.append((s, 1))
            events.append((e, -1))

    if not events:
        return (0, None)

    events.sort()

    max_count = 0
    earliest = None
    current = 0
    i = 0
    n = len(events)

    while i < n:
        t = events[i][0]
        while i < n and events[i][0] == t:
            current += events[i][1]
            i += 1
        if current > max_count:
            max_count = current
            earliest = t

    return (max_count, earliest)
```

This looks good. Let me verify once more with a tricky case:

Bookings: [(1, 3), (2, 4), (3, 5)]
- At t=1: (1,3) active. Count = 1.
- At t=2: (1,3), (2,4) active. Count = 2.
- At t=3: (2,4), (3,5) active. Count = 2. (Note: (1,3) is NOT active at t=3 since 3 < 3 is false.)
- At t=4: (3,5) active. Count = 1.
- At t=5: none. Count = 0.

Max is 2, earliest is 2.

Events: (1,1), (3,-1), (2,1), (4,-1), (3,1), (5,-1)
Sorted: (1,1), (2,1), (3,-1), (3,1), (4,-1), (5,-1)

Sweep:
- t=1: current = 1. max=1, earliest=1.
- t=2: current = 2. max=2, earliest=2.
- t=3: current = 2-1+1 = 2. max stays 2.
- t=4: current = 2-1 = 1.
- t=5: current = 1-1 = 0.

Result: (2, 2). Correct!

I'm confident the solution is correct and efficient.