Let me analyze the problem:

1. `count_active(bookings, queries)`: For each query time `t`, count how many bookings `(start, end)` satisfy `start <= t < end`.

2. `max_overlap(bookings)`: Find the maximum number of bookings covering a single time point, and the earliest time at which that maximum is reached. If no booking covers any time (all have start == end), return `(0, None)`.

Constraints: up to 200,000 bookings and 200,000 queries, times between -10^9 and 10^9. Must finish in under 2 seconds in CPython.

**Approach for `count_active`:**

For each booking `(start, end)`, it covers time `t` when `start <= t < end`.

I can use a sweep line / difference array approach:
- For each booking `(start, end)`, add +1 at `start` and -1 at `end`.
- Sort all events.
- For each query, I need to find the prefix sum up to that query time.

Actually, let me think more carefully. The standard approach:
- Create events: for each booking `(s, e)`, add event `(s, +1)` and `(e, -1)`.
- Sort events by time.
- For a query `t`, the count is the sum of all deltas for events with time <= t, BUT we need to be careful: the -1 at `end` means the booking no longer covers `end`. So for query `t`, we want all `+1` events with `start <= t` minus all `-1` events with `end <= t`.

Wait, let me reconsider. A booking `(s, e)` covers `t` iff `s <= t < e`. So:
- The +1 at `s` means: for all `t >= s`, this booking contributes.
- The -1 at `e` means: for all `t >= e`, this booking no longer contributes.

So the count at time `t` = (number of bookings with `start <= t`) - (number of bookings with `end <= t`).

This is equivalent to: sort all starts, sort all ends. For query `t`:
- count_starts = number of starts <= t (using bisect_right on sorted starts)
- count_ends = number of ends <= t (using bisect_right on sorted ends)
- answer = count_starts - count_ends

This is O(n log n + q log n) which should be fast enough.

Let me verify: booking (2, 5). Query t=2: starts <= 2: yes (1). ends <= 2: no (0). Answer: 1. Correct (2 <= 2 < 5).
Query t=5: starts <= 5: yes (1). ends <= 5: yes (1). Answer: 0. Correct (5 < 5 is false).
Query t=4: starts <= 4: yes (1). ends <= 4: no (0). Answer: 1. Correct.

Great, this approach works.

**Approach for `max_overlap`:**

I need to find the maximum number of bookings covering any single time point, and the earliest such time.

Using the sweep line approach:
- Events: for each booking `(s, e)` where `s < e` (skip zero-length), add `(s, +1)` and `(e, -1)`.
- Sort events by time. For events at the same time, process -1 before +1? No wait...

Actually, let me think about this differently. The count at time `t` is:
- (number of bookings with `start <= t`) - (number of bookings with `end <= t`)

The maximum of this function over all `t` is what we want.

The function changes only at event points (starts and ends). Between consecutive event points, the count is constant. At an event point `t`, the count changes.

Actually, the count is a step function. It changes at each start and end point. The maximum will be achieved at some event point (specifically, at a start point, since that's where the count increases).

Wait, let me think again. The count function `f(t) = #{bookings: start <= t} - #{bookings: end <= t}`.

This is a non-decreasing function of... no, it's not monotonic. It goes up at starts and down at ends.

The maximum is achieved at some point. Since the function is piecewise constant (changes only at event points), the maximum is achieved at some event point or in an interval between event points.

Actually, the function is right-continuous in a sense. Let me think of it as: at any point `t`, the value is determined by how many starts are <= t and how many ends are <= t.

The function changes at each unique event time. Between two consecutive event times `a < b`, the function is constant. At time `a`, the function jumps (by the net change at `a`).

So the maximum is achieved at some event time (or in an interval starting at an event time).

To find the maximum and earliest time:
- Collect all events: for each booking `(s, e)` with `s < e`, add `(s, +1)` and `(e, -1)`.
- Sort by time. For the same time, we need to process all +1 before -1? No...

Wait. Let me reconsider. At time `t`, the count is `#{s_i <= t} - #{e_i <= t}`. This is well-defined for any `t`.

If I sort all event times and sweep through them, at each event time `t`, I apply all the deltas at that time. The count after applying all deltas at time `t` gives the count at time `t` (and for all times until the next event).

But wait - at time `t`, if there's a start at `t` and an end at `t`, the start means the booking starts covering `t`, and the end means the booking stops covering `t`. So at time `t`:
- A booking with `start = t` covers `t` (since `t <= t < end`).
- A booking with `end = t` does NOT cover `t` (since `start <= t < t` is false).

So at time `t`, the count includes all starts at `t` but excludes all ends at `t`. This means:
- Process all +1 (starts) at time `t` first, then all -1 (ends) at time `t`.
- The count after processing +1s at time `t` (before -1s) is the count at time `t`.

Actually wait, let me re-derive. Count at time `t` = #{bookings with start <= t} - #{bookings with end <= t}.

If I sweep through sorted event times, maintaining a running count:
- Before processing events at time `t`, the count reflects all events at times < t.
- At time `t`, I add all +1s (starts at t) and all -1s (ends at t).
- After processing all events at time `t`, the count = #{starts <= t} - #{ends <= t} = count at time `t`.

But the count at time `t` should include starts at `t` and exclude ends at `t`. Let's verify:
- #{starts <= t} includes starts at t. ✓
- #{ends <= t} includes ends at t. ✓
- So count = #{starts <= t} - #{ends <= t} correctly includes starts at t and excludes ends at t. ✓

So after processing ALL events at time `t` (both +1 and -1), the running count equals the count at time `t`.

But wait, what about the interval between `t` and the next event time `t'`? For any `x` with `t < x < t'`, the count is the same as at time `t` (since no events happen in between). Actually no - the count at time `x` for `t < x < t'` is #{starts <= x} - #{ends <= x}. Since there are no events between `t` and `t'`, this equals #{starts <= t} - #{ends <= t} = count at time `t`.

So the count is constant on each interval `[t_i, t_{i+1})` where `t_i` are the sorted unique event times.

Therefore, the maximum is achieved at some event time (the left endpoint of some interval). And the earliest time achieving the maximum is the earliest event time where the running count (after processing all events at that time) reaches the maximum.

Wait, but I need to be more careful. The count at time `t` (an event time) is the value after processing all events at `t`. And this value persists until the next event time. So the "earliest time" at which the maximum is reached is the earliest event time where the post-event count equals the maximum.

Let me code this up:

```python
def max_overlap(bookings):
    if not bookings:
        return (0, None)
    
    events = []
    for s, e in bookings:
        if s < e:  # skip zero-length
            events.append((s, 1))
            events.append((e, -1))
    
    if not events:
        return (0, None)
    
    events.sort()
    
    max_count = 0
    max_time = None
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
            max_time = t
    
    return (max_count, max_time)
```

Wait, but there's a subtlety. The count at time `t` is the value AFTER processing all events at `t`. But what if the maximum is achieved in the middle of processing events at time `t`? For example, if at time `t` we have a +1 and a -1. After the +1, count goes up. After the -1, count goes back down. The "true" count at time `t` is after both are applied.

But actually, the count at time `t` is well-defined: it's #{starts <= t} - #{ends <= t}. This is the value after ALL events at time `t` are processed. So we should only check the count after all events at time `t` are processed.

Hmm, but wait. Consider two bookings: (1, 3) and (2, 4). 
- Events: (1, +1), (2, +1), (3, -1), (4, -1)
- At t=1: count = 1
- At t=2: count = 2
- At t=3: count = 1
- At t=4: count = 0
- Max is 2 at time 2. Correct.

Another example: (1, 3) and (3, 5).
- Events: (1, +1), (3, +1), (3, -1), (5, -1)
- At t=1: count = 1
- At t=3: count = 1 + 1 - 1 = 1
- At t=5: count = 0
- Max is 1 at time 1.

Let's verify: at time 3, booking (1,3) doesn't cover 3 (since 3 < 3 is false), booking (3,5) covers 3 (since 3 <= 3 < 5). So count at 3 is 1. Correct.

Another example: (1, 5) and (3, 3). The second is zero-length, skip it.
- Events: (1, +1), (5, -1)
- At t=1: count = 1
- At t=5: count = 0
- Max is 1 at time 1. Correct.

What about (1, 3) and (2, 2)? Second is zero-length.
- Events: (1, +1), (3, -1)
- At t=1: count = 1
- At t=3: count = 0
- Max is 1 at time 1. Correct.

Now, what about the "earliest time" requirement? Since we process events in order and only update max_time when we find a strictly greater count, the first time we hit the maximum will be the earliest. ✓

But wait - what if the maximum is 0? That happens when all bookings are zero-length. In that case, we return (0, None). My code handles this because if all bookings are zero-length, `events` will be empty, and we return (0, None).

Actually, what if there are no bookings at all? `bookings` is empty. Then `events` is empty, return (0, None). ✓

What if there are bookings but all are zero-length? Same thing. ✓

What if there's at least one non-zero-length booking? Then `events` is non-empty, and `max_count` will be at least 1 (since at the start of any non-zero booking, the count is at least 1). So `max_time` will be set. ✓

Now let me think about performance. Sorting 400,000 events (2 per booking) is O(n log n) which is fine. The sweep is O(n). Total O(n log n).

For `count_active`:
- Sort starts: O(n log n)
- Sort ends: O(n log n)
- For each query, bisect: O(log n)
- Total: O(n log n + q log n)

This should be well within 2 seconds for 200,000 elements.

Let me also consider: can I use `bisect_right` from the `bisect` module? Yes.

```python
from bisect import bisect_right

def count_active(bookings, queries):
    starts = sorted(s for s, e in bookings)
    ends = sorted(e for s, e in bookings)
    return [bisect_right(starts, t) - bisect_right(ends, t) for t in queries]
```

Wait, I need to double-check. `bisect_right(starts, t)` gives the number of elements in `starts` that are <= t. Yes, that's correct.

Let me verify with an example:
- Bookings: [(1, 5), (2, 3)]
- starts = [1, 2], ends = [3, 5]
- Query t=1: bisect_right([1,2], 1) = 1, bisect_right([3,5], 1) = 0. Answer: 1. ✓ (booking (1,5) covers 1)
- Query t=2: bisect_right([1,2], 2) = 2, bisect_right([3,5], 2) = 0. Answer: 2. ✓ (both cover 2)
- Query t=3: bisect_right([1,2], 3) = 2, bisect_right([3,5], 3) = 1. Answer: 1. ✓ (only (1,5) covers 3)
- Query t=5: bisect_right([1,2], 5) = 2, bisect_right([3,5], 5) = 2. Answer: 0. ✓ (neither covers 5)

Now let me think about edge cases for `max_overlap`:
- What if the maximum count is achieved at a time that's not an event time? That can't happen because the count only changes at event times, and between event times it's constant. The value in the interval `[t_i, t_{i+1})` equals the value at `t_i`. So the maximum is always achieved at some event time.

Wait, actually I need to be more careful. The count at time `t` for `t` between two consecutive event times `a < b` (with no events in between) is the same as the count at time `a`. So the "earliest time" at which the maximum is achieved would be `a` (the event time), not some time in between.

But what about times before the first event? If the first event is at time `a`, then for all `t < a`, the count is 0. So the maximum (if > 0) is not achieved before the first event.

What about times after the last event? After the last event, the count is 0 (all bookings have ended). So the maximum (if > 0) is not achieved after the last event.

So the maximum is always achieved at some event time, and my algorithm correctly finds it.

Let me also think about: what if there are multiple events at the same time, and the maximum is achieved "in the middle" of processing them? For example, events at time 5: +1, +1, -1. After all three, count increases by 1. But after the first two, count increased by 2. Is the "true" count at time 5 the value after all three?

Yes! Because the count at time `t` is defined as #{starts <= t} - #{ends <= t}. All starts at time 5 are <= 5, and all ends at time 5 are <= 5. So the count at time 5 includes all starts at 5 and subtracts all ends at 5. The "intermediate" values during processing don't correspond to any actual time.

So my algorithm is correct: process all events at a time, then check the count.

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
    max_time = None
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
            max_time = t
    
    return (max_count, max_time)
```

Hmm, let me think about performance more carefully. For 200,000 bookings:
- `count_active`: sorting two lists of 200,000 elements, then 200,000 bisect operations. Should be fast.
- `max_overlap`: creating 400,000 events, sorting them, then a linear sweep. Should be fast.

The sorting of 400,000 tuples in Python... that should be well under 2 seconds.

Actually, let me think about whether I can optimize the event creation. Instead of appending to a list, I could use a list comprehension or similar. But for 200,000 elements, the append approach should be fine.

Let me also consider: for `max_overlap`, instead of creating a list of (time, delta) tuples, I could separate into starts and ends lists and merge them. But the tuple approach is simpler and should be fast enough.

Actually, one potential optimization: instead of sorting tuples, I could sort the starts and ends separately and then merge. But that's more complex and the tuple sort should be fine.

Let me also think about whether `events.sort()` on 400,000 tuples is fast enough in CPython. Python's Timsort is O(n log n) and for 400,000 elements, that's about 400,000 * 19 ≈ 7.6 million comparisons. Each comparison of tuples is fast (integer comparison). This should be well under 1 second.

I think the solution is correct and efficient. Let me write the final version.

One more thought: for `count_active`, I'm using a list comprehension with `bisect_right`. For 200,000 queries, that's 200,000 calls to `bisect_right` on a list of 200,000 elements. Each call is O(log n) ≈ 18 comparisons. Total: ~3.6 million comparisons. Very fast.

I'm satisfied with the solution. Let me write it up cleanly.