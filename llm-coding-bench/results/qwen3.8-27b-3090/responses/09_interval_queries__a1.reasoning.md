Let me analyze the problem:

1. `count_active(bookings, queries)`: For each query time `t`, count how many bookings `(start, end)` satisfy `start <= t < end`.

2. `max_overlap(bookings)`: Find the maximum number of bookings covering any single time point, and the earliest time at which that maximum is reached.

Constraints:
- Up to 200,000 bookings and 200,000 queries
- Times between -10^9 and 10^9
- Must finish in under 2 seconds in CPython
- Standard library only

Let me think about efficient approaches:

**For `count_active`:**
- For each booking `(start, end)`, it covers time `t` when `start <= t < end`.
- For a query `t`, we need to count bookings where `start <= t` AND `end > t`.
- This equals: (number of bookings with `start <= t`) - (number of bookings with `end <= t`).
- So I can sort all starts, sort all ends, and for each query use binary search (bisect).
- `count = bisect_right(starts, t) - bisect_right(ends, t)`

Wait, let me verify: A booking covers `t` if `start <= t < end`, i.e., `start <= t` AND `end > t`.
- Number of bookings with `start <= t`: `bisect_right(starts, t)`
- Number of bookings with `end <= t`: `bisect_right(ends, t)` (these are bookings where `end <= t`, meaning they do NOT cover `t`)
- So count = `bisect_right(starts, t) - bisect_right(ends, t)`

Let me verify with an example: booking (1, 5), query t=3.
- starts = [1], ends = [5]
- bisect_right([1], 3) = 1
- bisect_right([5], 3) = 0
- count = 1 - 0 = 1 ✓

Query t=5:
- bisect_right([1], 5) = 1
- bisect_right([5], 5) = 1
- count = 1 - 1 = 0 ✓ (since 5 is not < 5)

Query t=0:
- bisect_right([1], 0) = 0
- bisect_right([5], 0) = 0
- count = 0 - 0 = 0 ✓

This approach is O(n log n + q log n) which should be fast enough.

**For `max_overlap`:**
- We need to find the maximum number of overlapping bookings at any point in time, and the earliest such time.
- Classic sweep line approach: create events (start, +1) and (end, -1), sort by time, sweep through.
- But we need the earliest time where the maximum is reached.

Let me think more carefully. We have events:
- At time `start`: +1 (booking starts)
- At time `end`: -1 (booking ends)

We sort events by time. At each time point, we process all events at that time. The key insight is that at a given time `t`, the number of active bookings is the sum of all +1 events at times <= t minus all -1 events at times <= t.

Wait, but we need to be careful about the ordering. At time `t`:
- Bookings with `start == t` become active (they cover `t`)
- Bookings with `end == t` become inactive (they don't cover `t`)

So at time `t`, the active count = (number of starts <= t) - (number of ends <= t).

This is the same formula as before! So the maximum overlap is the maximum of `bisect_right(starts, t) - bisect_right(ends, t)` over all relevant time points.

But what are the "relevant time points"? The maximum can only change at event times (starts or ends). Actually, the function `f(t) = count(starts <= t) - count(ends <= t)` is a step function that changes only at start and end times. Between consecutive event times, it's constant.

So I need to evaluate `f(t)` at all event times and find the maximum.

Actually, let me think about this differently. The sweep line approach:
1. Create events: for each booking (s, e), add (s, +1) and (e, -1).
2. Sort events by time. For events at the same time, process -1 before +1? No wait...

Actually, let me reconsider. At time `t`:
- A booking (s, e) is active if s <= t < e.
- So at time `t`, bookings with s == t are active, and bookings with e == t are NOT active.

If I sweep through time:
- When I reach a start time `s`, the booking becomes active.
- When I reach an end time `e`, the booking becomes inactive.

So the order at the same time: ends should be processed before starts? No...

Let me think again. At time `t`:
- Active bookings = those with s <= t AND e > t.

If I'm sweeping and I'm at time `t`:
- I should first remove bookings that end at `t` (they were active before `t` but not at `t`).
- Then add bookings that start at `t` (they become active at `t`).

Wait no. Let me think of it as: I'm computing the count at each time point.

At time `t`, count = (number of starts <= t) - (number of ends <= t).

So if I sort all unique event times and compute this at each, I get the answer.

But actually, the maximum of this step function occurs at some event time. Specifically, it occurs right after a start event (or at a start event). Let me think...

The function f(t) = count(starts <= t) - count(ends <= t) is non-decreasing between consecutive event times (it's constant there). It jumps up at start times and jumps down at end times.

So the maximum is achieved at some start time (or at time -infinity if no bookings exist, but that gives 0).

Actually, the maximum is achieved at the time just before an end event, or at a start event. Let me think more carefully.

Between two consecutive event times t1 < t2, f(t) is constant. At t1, f jumps (up for starts, down for ends). So the maximum is achieved at some event time.

More specifically: f(t) increases at start times and decreases at end times. So the maximum is achieved at a start time (the value right after processing that start).

Wait, but what if multiple events happen at the same time? At time t, if there are k starts and m ends, then f jumps by k - m. The value at time t is the cumulative sum.

Let me just use the sweep line:
1. Collect all events: (time, delta) where delta is +1 for start, -1 for end.
2. Sort by time.
3. Sweep through, maintaining a running count.
4. Track the maximum and the earliest time it's achieved.

But I need to be careful: at a given time `t`, the count is the sum of all deltas for events at times <= t. So I should group events by time and process them together.

Algorithm:
1. Create list of (time, delta) events.
2. Sort by time.
3. Group by time, sum deltas for each time.
4. Sweep: running_sum += delta_at_time. If running_sum > max, update max and earliest_time.

Wait, but I need to be careful about what "at time t" means. Let me re-derive:

f(t) = #{bookings with start <= t} - #{bookings with end <= t}

This is a step function. It changes value only at times that are either a start or an end of some booking. Between consecutive such times, it's constant.

The value at time t (for t being an event time) is:
f(t) = (total starts at times <= t) - (total ends at times <= t)

So if I sort all event times and compute the cumulative sum, I get f at each event time. The maximum of f over all real numbers is the maximum of f over all event times (since f is constant between event times, and the value between t_i and t_{i+1} equals f(t_i)).

Wait, is that right? f(t) for t in (t_i, t_{i+1}) equals f(t_i) because no events happen in between. And f(t_i) includes all events at time t_i. So yes, the maximum is achieved at some event time.

But what about times before the first event? f(t) = 0 for t < min_event_time. And after the last event, f(t) = 0 (assuming all bookings are finite). So the maximum is either 0 (if no bookings cover any time) or achieved at some event time.

So the algorithm is:
1. Create events: for each (s, e) with s < e (skip if s == e since it covers nothing), add (s, +1) and (e, -1).
2. Sort events by time.
3. Group by time, compute net delta at each time.
4. Sweep: running += delta. Track max and earliest time.

Wait, but I should skip bookings where start == end since they cover nothing. Actually, if start == end, then the +1 and -1 cancel out at the same time, so it doesn't matter whether I include them or not. Let me just include them for simplicity (they'll cancel).

Actually, for performance, let me just include all bookings. If s == e, the +1 and -1 at the same time cancel out.

Let me code this up:

```python
from bisect import bisect_right

def count_active(bookings, queries):
    starts = [s for s, e in bookings]
    ends = [e for s, e in bookings]
    starts.sort()
    ends.sort()
    return [bisect_right(starts, t) - bisect_right(ends, t) for t in queries]

def max_overlap(bookings):
    if not bookings:
        return (0, None)
    
    events = []
    for s, e in bookings:
        if s < e:  # only if it covers something
            events.append((s, 1))
            events.append((e, -1))
    
    if not events:
        return (0, None)
    
    events.sort()
    
    max_count = 0
    max_time = None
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

Wait, let me reconsider the `max_overlap` function. The problem says "the maximum number of bookings covering a single time, and the earliest time at which that maximum is reached."

So I need to find the maximum value of f(t) over all t, and the smallest t where f(t) achieves that maximum.

My sweep line approach: I process events in order of time. At each event time, I update the running count. The running count after processing all events at time t is f(t). I track the maximum and the earliest time.

But wait - could the maximum be achieved at a time that's NOT an event time? No, because f is constant between event times, and the value between t_i and t_{i+1} is f(t_i). So the maximum is always achieved at some event time (or at -infinity, which gives 0).

Actually wait, I need to be more careful. f(t) for t in [t_i, t_{i+1}) is f(t_i). So the value "between" t_i and t_{i+1}" is f(t_i), which is the same as the value at t_i. So the maximum is achieved at some event time.

But what about the earliest time? If the maximum is M, and it's first achieved at event time t_k, then the earliest time is t_k (since for all t < t_k, f(t) < M, and at t = t_k, f(t) = M).

Hmm wait, actually I need to be more careful. Let's say events are at times 1, 3, 5. f(1) = 2, f(3) = 3, f(5) = 1. The maximum is 3, achieved at t=3. But what about t=2? f(2) = f(1) = 2 (since no events between 1 and 3). So the earliest time where f = 3 is t=3.

What if f(1) = 3, f(3) = 3, f(5) = 1? Then the maximum is 3, first achieved at t=1.

My algorithm handles this correctly because I process events in order and only update max_time when running > max_count (strictly greater).

Let me also consider: what if all bookings have start == end? Then no booking covers any time, and we should return (0, None). My code handles this because events will be empty (I skip s == e).

Actually wait, I said I'd include them for simplicity, but then I'd have events. Let me just skip them to be safe and clean.

Let me also think about performance:
- `count_active`: O(n log n + q log n) for sorting and binary searches. With n, q up to 200k, this is about 200k * 18 = 3.6M operations for the binary searches, plus sorting. Should be well under 2 seconds.
- `max_overlap`: O(n log n) for sorting events. With n up to 200k, 400k events to sort. Should be fine.

Let me also think about whether I can optimize `count_active` further. Using `bisect_right` in a list comprehension should be fast enough.

Actually, let me reconsider the performance. 200,000 queries, each doing two bisect_right calls on a list of 200,000 elements. Each bisect_right is O(log n) ≈ 18 comparisons. So total is about 200,000 * 2 * 18 = 7.2M comparisons. In CPython, this should be well under 2 seconds.

For `max_overlap`, sorting 400,000 tuples should be fast (Python's Timsort is efficient).

Let me also consider: should I use `array` module or numpy? No, standard library only, and lists should be fine.

One more thought: for `count_active`, I could also use a sweep line approach if queries are sorted, but the bisect approach is simpler and should be fast enough.

Let me finalize the code:

```python
from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = [s for s, e in bookings]
    ends = [e for s, e in bookings]
    starts.sort()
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
    max_time = None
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

Wait, I want to double-check the `max_overlap` logic with an example.

Bookings: [(1, 5), (2, 4), (3, 7)]

Events: (1, +1), (5, -1), (2, +1), (4, -1), (3, +1), (7, -1)
Sorted: (1, +1), (2, +1), (3, +1), (4, -1), (5, -1), (7, -1)

Sweep:
- t=1: running = 1. max = 1, time = 1
- t=2: running = 2. max = 2, time = 2
- t=3: running = 3. max = 3, time = 3
- t=4: running = 2.
- t=5: running = 1.
- t=7: running = 0.

Result: (3, 3). Let's verify: at t=3, bookings (1,5), (2,4), (3,7) all cover 3. Yes, 3 bookings. ✓

Another example: Bookings: [(1, 3), (1, 3)]
Events: (1, +1), (3, -1), (1, +1), (3, -1)
Sorted: (1, +1), (1, +1), (3, -1), (3, -1)

Sweep:
- t=1: delta = 2, running = 2. max = 2, time = 1
- t=3: delta = -2, running = 0.

Result: (2, 1). At t=1, both bookings cover it. ✓

Edge case: Bookings: [(5, 5)]
s == e, so no events. Return (0, None). ✓

Edge case: Bookings: []
No events. Return (0, None). ✓

I think the solution is correct. Let me also make sure the type hints are correct for Python 3.10+ (using `int | None`).

Actually, let me reconsider performance. The inner while loop in `max_overlap` could be a concern if many events share the same time. But in the worst case, all 400k events are at the same time, and the inner loop runs 400k times. That's still O(n) total, so it's fine.

One potential optimization: instead of creating a list of tuples and sorting, I could use two separate sorted lists (starts and ends) and merge them. But the tuple sort should be fine for 400k elements.

Actually, let me think about whether there's a faster way to do `max_overlap`. 

Alternative: sort starts and ends separately. Then use two pointers to sweep.

```python
def max_overlap(bookings):
    starts = sorted(s for s, e in bookings if s < e)
    ends = sorted(e for s, e in bookings if s < e)
    
    if not starts:
        return (0, None)
    
    max_count = 0
    max_time = None
    i = j = 0
    n = len(starts)
    
    while i < n:
        # Process all events at the current minimum time
        t = min(starts[i], ends[j]) if j < n else starts[i]
        # ... this gets complicated
```

Actually the two-pointer approach is trickier. Let me stick with the events approach.

Hmm, but actually there's a subtlety. Let me reconsider.

With the events approach, at time t, the count is:
f(t) = #{starts <= t} - #{ends <= t}

This is correct because a booking (s, e) contributes +1 if s <= t and -1 if e <= t. Net contribution is +1 if s <= t < e (active), 0 if t < s (not started) or t >= e (ended).

Wait: if s <= t and e <= t, net is 0. If s <= t and e > t, net is +1. If s > t, net is 0 (regardless of e, since e >= s > t). So yes, f(t) = #{starts <= t} - #{ends <= t} gives the count of active bookings at time t. ✓

I'm confident the solution is correct. Let me write the final version.

Actually, one more thought on performance: for `count_active`, the list comprehension with bisect_right should be quite fast since bisect_right is implemented in C. Let me estimate: 200k queries * 2 bisect calls * ~18 comparisons each = ~7.2M C-level comparisons. This should take well under a second.

For `max_overlap`, sorting 400k tuples: Python's sort is O(n log n) with a good constant. 400k * 19 ≈ 7.6M comparisons. Each comparison of tuples of (int, int) is fast. Should be well under a second.

I'm satisfied with the solution. Let me write it up cleanly.