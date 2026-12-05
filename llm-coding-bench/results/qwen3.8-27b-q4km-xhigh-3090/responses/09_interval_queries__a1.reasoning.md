We need answer with one Python code block only. Need design solution.py. Need implement count_active and max_overlap efficient for 200k bookings/queries, times int. Standard library only. Need under 2 sec CPython. Need think carefully.

We need produce complete file.

Problem: bookings half-open intervals [start,end). count_active: for each query time, number intervals with start <= t < end. Up to 200k each. Need O((n+q) log n) maybe okay in 2 sec? Python 200k log 200k ~ 3.6M operations; bisect in C fast. Need sort starts and ends. For each query: active = bisect_right(starts, t) - bisect_left(ends, t)? Let's verify: intervals covering t: start <= t => count starts <= t = bisect_right(starts, t). end > t => count ends <= t = bisect_left(ends, t) (since end <= t not covering). So active = bisect_right(starts,t) - bisect_left(ends,t). For start==end zero length: start<=t and end<=t? If t=start=end, start counted, end counted, cancels. If t<start no. If t>=end? start counted, end counted, cancels. Good.

Need optimize: local variables, list comprehension? For 200k queries, two bisects each. bisect module functions in C? Python's bisect is Python? In CPython, _bisect C accelerator used. So fast. Sorting 200k ints each. Good.

max_overlap: maximum number covering a single time, earliest time. Need sweep line over events. Intervals half-open. At a time t, active changes: starts at t add, ends at t remove. For half-open, at exact time t, intervals ending at t are not active, intervals starting at t are active. So event ordering at same coordinate: process ends before starts? Let's derive. We want max active over all integer times? Times are integers between -1e9 and 1e9, but bookings endpoints integer. Active count is piecewise constant on intervals between endpoints. Since half-open integer intervals, active at integer t. Need earliest time at which max reached. If max >0, earliest time is some start? Actually active count can only increase at starts. The earliest time where max reached will be a start time (or maybe -infinity? no). If zero-length intervals don't cover. Need return (0,None) if no booking covers any time (all start==end or no bookings).

Sweep: create events: for each (s,e) if s<e: at s +1, at e -1. To compute active after processing events at coordinate x. For half-open, at x, active = previous active - ends_at_x + starts_at_x. Because intervals ending at x not active at x, intervals starting at x active. So process ends then starts, or aggregate delta = starts - ends and active += delta at x. But if we update active by delta = starts - ends, that's equivalent: previous active before x (on [prev,x)) minus ends + starts. At x active after delta. Need max after applying delta at each coordinate. Earliest time: if active > best, update best, best_time=x. Since we process coordinates ascending, first time active reaches new max. But careful: if active max occurs over interval [x, next_x) and x is a start coordinate? If active after delta at x is max, earliest time is x. If active max occurs after no event? active constant between events, earliest is previous event coordinate. So checking after each event coordinate works.

Need efficient event aggregation. n=200k. Could create list of events (time, delta) length up to 400k, sort. Then sweep. Sorting 400k tuples maybe okay but maybe 2 sec? Need optimize. Alternative sort starts and ends separately and two-pointer sweep, avoiding tuple sort? Need max and earliest. We can sort starts and ends (only non-zero intervals). Then sweep over unique event times from starts and ends. At each time x, active += count_starts_at_x - count_ends_at_x. Need process all starts/ends at x. Since sorted arrays, can two-pointer. Complexity O(n log n) sorting two lists of up to 200k each, less memory than 400k tuples. Need handle zero-length intervals: exclude if s==e. If no valid intervals return (0,None).

Two-pointer algorithm:
starts = sorted(s for s,e in bookings if s<e)
ends = sorted(e for s,e in bookings if s<e)
i=j=0; active=0; best=0; best_time=None
while i < len(starts) or j < len(ends):
    next_time = min(starts[i] if i<n else INF, ends[j] if j<m else INF)
    # process all ends at next_time first? If using delta starts-ends order doesn't matter for final active at time. But for max at exact time, active after both. If we process ends then starts and check after starts, okay. If process starts then ends and check after ends? Need final. Simpler: count s_count, e_count at next_time, active += s_count - e_count, then check.
    while i<n and starts[i]==next_time: i++
    while j<m and ends[j]==next_time: j++
    active += (i - old_i) - (j - old_j)
    if active > best: best=active; best_time=next_time
Return best,best_time.

But is it possible best occurs at time before first event? no active 0. If all zero-length, no valid intervals, return 0 None. If valid intervals, best >=1. Earliest time? Suppose interval [5,10). starts [5], ends [10]. next=5 active=1 best=5. Good. Suppose intervals [5,7), [7,10). At 5 active=1 best=5; at 7: ends 1 starts 1 active=1 not >. Earliest max 5. Good. Suppose [5,10), [7,12), [7,12). At 5 active=1 best=5; at 7 active=3 best=7. Good. Suppose [5,7), [6,8). At 5 active=1 best=5; at 6 active=2 best=6. Good.

Need consider integer times only? If endpoints integer, active count changes at endpoints. Earliest time at which max reached among all integer t. If max occurs on interval [x,y) where x is event coordinate. If x maybe end coordinate? Active after processing at x could be max due to starts at x. If no starts at x but active carried from previous, earliest would have been previous coordinate. So checking after each event coordinate ascending works.

Potential issue: if active becomes max at a coordinate where only ends occur? active decreases, cannot become new max. So no.

Performance: building starts/ends with list comprehensions. For max_overlap, if we filter s<e. Could do:
starts=[]; ends=[]; append_s=starts.append; append_e=ends.append
for s,e in bookings:
    if s<e: append_s(s); append_e(e)
if not starts: return (0,None)
starts.sort(); ends.sort()
...
This avoids generator overhead? Fine.

count_active: Need handle empty bookings. starts=[] ends=[]; bisect works. For each query: bisect_right(starts, t) - bisect_left(ends, t). Could use local variables. Return list.

Potential optimization: If no bookings, return [0]*len(queries). If no valid? For count_active zero-length intervals don't cover; starts and ends include zero-length? If include zero-length, formula cancels for all t? Let's test zero-length [5,5]. For t=5: bisect_right(starts,5)=1, bisect_left(ends,5)=1 =>0. For t=4: 0-0=0. t=6:1-1=0. So zero-length can be included safely. But for max_overlap need exclude. For count_active, including zero-length increases sort size but okay. Could filter s<e to reduce. But if all zero-length, starts empty. Formula works. Filtering may save. Need ensure if start==end, no cover. We can filter in count_active too: starts = [s for s,e in bookings if s<e]; ends = [e for s,e in bookings if s<e]. But if we filter, formula still works. If no valid, return zeros. This may be faster for many zero-length but extra if. For 200k, fine.

But careful: If we filter zero-length, active = bisect_right(starts,t) - bisect_left(ends,t). Since all intervals valid. Good.

Could there be negative times; bisect handles.

Need type hints? list[tuple[int,int]] requires Python 3.9? tuple[int,int] okay 3.9, int | None 3.10. The prompt uses. We can include from __future__? Not necessary if Python 3.10. But to be safe? Standard library only. Could use typing? But prompt expects. Use `def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:` and `def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:`. If environment Python 3.9, `int | None` fails. But prompt uses that syntax, likely 3.10+. Could avoid union syntax by `tuple[int, Optional[int]]` with typing import. But they specified. To maximize compatibility, use `from __future__ import annotations`? Then annotations are strings, `int | None` okay in 3.7? Actually future annotations allows PEP 604? In 3.7, `int | None` in annotation string not evaluated, so okay. But `list[tuple[int,int]]` also string. Could include `from __future__ import annotations` for compatibility. But if runtime 3.9, built-in generics okay? `list[...]` okay 3.9. `int | None` with future okay. But no need maybe.

Need ensure no extra output. One code block.

But let's deeply analyze performance and possible hidden pitfalls.

Limits: 200k bookings and queries, under 2 seconds CPython. Sorting two lists of 200k ints ~ 0.05-0.1s each? Actually Python sort 200k ints ~ 0.03-0.05. Bisect 400k calls? For count_active 200k queries * 2 bisect = 400k C calls, each log ~18 comparisons in C? _bisect uses PyObject_RichCompareBool? Comparisons of Python ints in C. 400k*18 ~7.2M int compares, maybe ~0.3-0.5s. List building ~0.02. Should be under 2.

max_overlap two-pointer: after sorting, while loops over events. Need implement efficiently. Naive while with min and inner while may be okay 400k iterations. But need optimize to avoid function calls. Use local variables.

Pseudo:
from bisect import bisect_right, bisect_left

def count_active(bookings, queries):
    starts = []
    ends = []
    app_s = starts.append
    app_e = ends.append
    for s, e in bookings:
        if s < e:
            app_s(s); app_e(e)
    if not starts:
        return [0] * len(queries)
    starts.sort()
    ends.sort()
    br = bisect_right; bl = bisect_left
    return [br(starts, t) - bl(ends, t) for t in queries]

List comprehension with local br, bl, starts, ends. Good.

max_overlap:
def max_overlap(bookings):
    starts=[]; ends=[]; app_s=...; app_e=...
    for s,e in bookings:
        if s<e: app_s(s); app_e(e)
    n=len(starts)
    if n==0: return (0,None)
    starts.sort(); ends.sort()
    i=j=0; active=0; best=0; best_time=None
    # Use n local, m=n
    while i < n or j < n:
        # get next time
        si = starts[i] if i < n else None
        ej = ends[j] if j < n else None
        if si is None:
            x = ej
        elif ej is None:
            x = si
        elif si < ej:
            x = si
        else:
            x = ej
        # count starts at x
        i0 = i
        while i < n and starts[i] == x:
            i += 1
        j0 = j
        while j < n and ends[j] == x:
            j += 1
        active += (i - i0) - (j - j0)
        if active > best:
            best = active
            best_time = x
    return (best, best_time)

Potential issue: If next time is an end time less than start, active decreases. We still check active > best (false). Fine. But if active becomes negative? Should not if events valid? At an end time, there must have been starts earlier, active >= ends at that time? With multiple intervals, active before processing end >= number ending? Since all intervals start<end, yes active nonnegative. But if zero-length excluded. Good.

Could optimize event sweep by merging sorted starts and ends in one pass without inner while? Maybe use groupby? Inner while total O(n). Fine.

But there is a subtle issue with earliest time and simultaneous starts/ends. We compute active after both. Suppose at time x, active before x = 5, ends=5, starts=5, after=5. best maybe 5 from earlier. No update. If best was 4 before, after=5 update at x. Is earliest time x? Yes because at x active 5 due to starts at x, even though ends also at x. Good.

What if active before x = 5, ends=0, starts=0? no event. Not processed.

What if max occurs at time x where active after x = best, but x is an end time and active before x was higher? Then max earlier. If active after x equals best and best not set? Could active after x be max and x only end? That would mean active before x > after x, so before x higher, max earlier. So no.

Alternative event sorting with deltas: Could be simpler but tuple sort slower. Two-list good.

Need consider memory: bookings list of tuples 200k, starts/ends lists 200k each. Fine.

Could we avoid filtering in count_active to reduce branch? Branch okay. If no zero-length, branch always true. If many zero-length, reduces sort. Good.

Potential micro-optimizations:
- Use `bookings` iteration: `for s, e in bookings:` tuple unpacking.
- Use list comprehensions: `starts = [s for s, e in bookings if s < e]` and `ends = [e for s, e in bookings if s < e]` would iterate bookings twice. Better one pass append.
- Could use `starts_append = starts.append` etc.
- For count_active, if queries empty, return [] quickly? List comprehension handles. But if no starts, `[0]*len(queries)` good.
- Use `bisect` module: `from bisect import bisect_left, bisect_right`.

Could there be issue with `bisect_left(ends, t)` for valid intervals: count ends <= t. Since half-open, end == t not active. Good.

Let's test manually:
bookings [(1,3),(3,5)] queries [1,2,3,4,5]
starts [1,3], ends [3,5]
t=1: br=1, bl=0 =>1
t=2:1-0=1
t=3: br=2, bl=1 =>1 (second active)
t=4:2-1=1
t=5:2-2=0. Good.

max_overlap same: starts [1,3], ends [3,5]
x=1 active=1 best=1 time1
x=3 starts1 ends1 active=1 no update
x=5 active=0. Return (1,1). Good.

bookings [(2,2)] count queries [2] -> starts empty -> [0]. max -> (0,None). Good.

bookings [(0,10),(0,5),(5,10)] max: starts [0,0,5], ends [5,5,10]
x=0 active=2 best=2 time0
x=5 starts1 ends2 active=1
x=10 active=0. Return (2,0). At t=0 active 2, t=5 active 1. Good.

bookings [(0,5),(5,10),(5,10)] max: x=0 active1 best0; x=5 starts2 ends1 active2 best5; x=10 active0. At t=5 active 2. Good.

Now, is the maximum over a single time (integer) or continuous? It says time t integer? Bookings half-open integer intervals, query times integers. max_overlap: maximum number covering a single time, earliest time. Since endpoints integers, if continuous, same max and earliest? For half-open intervals with integer endpoints, active changes at endpoints. Earliest time of max could be a start endpoint. If continuous, same. If only integer times, same because endpoints integer and active constant on integer ranges? Suppose interval [0,1) covers integer 0 only. max at 0. Good.

Potential hidden requirement: `max_overlap` return earliest time at which maximum is reached. If maximum is 0, return (0,None). If no booking covers any time. What if bookings empty? return (0,None). Good.

Could there be bookings with start<end but no integer time covered? Since integer endpoints and start<end, if start and end are consecutive integers e.g. [0,1) covers integer 0. If times are integers, any start<end covers at least start. If continuous, covers interval. Good.

Now, need think about CPython 2 seconds. The two-pointer max_overlap with inner while and min selection may be okay. But can we make it faster? Let's estimate. 200k events each list. While outer up to number unique event times <=400k. Inner while total 400k. Python loop 400k outer + 400k inner = 800k iterations, fine. But each outer does condition checks. Under 0.1-0.2s. Sorting dominates.

count_active: list comprehension 200k with two C bisect calls. Should be fine. But 400k bisect calls maybe ~0.4s. Total under 2.

Could further optimize count_active by sorting queries and sweep? O((n+q) log n) sorting queries plus linear. But bisect likely faster than sorting queries? Sorting 200k queries ~0.05, then sweep 400k Python loops. Bisect C calls maybe faster. Need choose. Let's compare mentally: 400k bisect calls each ~log2(200k)=18 steps in C but each step calls PyObject_RichCompareBool? Actually _bisect module in C uses `PyObject_RichCompareBool(item, listitem, Py_EQ)`? It does binary search in C, but comparisons are C API calls to int compare. 7.2M comparisons. Python loop for sweep: sort queries (C) + 400k Python while iterations with simple int ops. Which is faster? Hard. Bisect likely okay. But 400k function calls to C (bisect) overhead maybe ~0.1us? Actually Python C function call overhead ~50-100 ns? More like 100 ns? 400k ~0.04s. Comparisons ~7M ~0.2s. Fine.

Could use `bisect_right` and `bisect_left` local. Good.

Potential issue: `list[tuple[int, int]]` annotation may require `from __future__ import annotations` if Python 3.8? But `list` generic introduced 3.9. If 3.8, fails. Prompt likely modern. Could avoid annotations? They asked implement functions, not necessarily annotations. But can include. To be safe across versions, use `from __future__ import annotations` and maybe no `typing`. In Python 3.7, `list[tuple[int,int]]` as annotation string not evaluated, okay. But `tuple[int, int]` inside string? future makes all annotations strings, so no evaluation. So compatible. But `from __future__ import annotations` is standard. Include? It adds nothing. If code run in Python 3.10, fine. If 3.7, `list` not subscriptable at runtime but annotation not evaluated, okay. However function signature default? no. So include for safety. But some linters? fine.

Need output only code block. No explanations.

Let's consider if there is a more subtle requirement: "Bookings are half-open integer intervals `(start, end)`: a booking covers time `t` when `start <= t < end`. A booking with `start == end` covers nothing. You may assume `start <= end`." They use parentheses but mean half-open. Good.

Could `count_active` be required to handle queries not sorted, return in query order. Our does.

Could `max_overlap` need earliest time among all times (not necessarily endpoint) where max reached. We return event coordinate. Suppose max active count is achieved first at time -infinity? no. Suppose active count max occurs immediately after a start at x, earliest x. Good.

Let's prove max_overlap algorithm:
Let S sorted starts, E sorted ends of non-empty intervals. Define A(t)=#s<=t - #e<=t. For t < min event A=0. A changes only at event coordinates. For any t in [x, next_event) where x is event coordinate (or -inf), A(t)=A(x) after processing events at x. The earliest time achieving global max M>0 is the smallest x such that A(x)=M, because if t in interval after x, x is earlier and same A. Since M>0, x must be a start event (or at least A increased). Our sweep processes event coordinates ascending and updates when A(x)>best. Thus returns earliest. Good.

Now, potential integer overflow? Python no.

Potential memory of returning list of ints 200k, fine.

Let's think about optimizing max_overlap further using `itertools`? Could use `heapq.merge`? No.

Alternative: Use difference array with dict? 400k dict entries, slower.

Could use `array`? no need.

Potential issue with `None` comparison in max_overlap: We use `si = starts[i] if i < n else None`, `ej = ends[j] if j < n else None`. If times can be None? no. But if si is None and ej is None? loop condition prevents. If one None, choose other. But if actual time could be None? no. This is okay. But comparing `si < ej` when one None avoided. Could use large INF to simplify:
INF = float('inf')
while i<n or j<n:
    x = starts[i] if i<n else INF
    y = ends[j] if j<n else INF
    if x < y: x = min? Actually:
    if i<n and (j==n or starts[i] < ends[j]): x=starts[i]
    elif j<n and (i==n or ends[j] < starts[i]): x=ends[j]
    else: x=starts[i] if i<n else ends[j]
But None approach fine.

However, using `None` sentinel and `si is None` works. But if `si` is None and `ej` is None? no. If `si` is None, x=ej (int). If `ej` is None, x=si. If both not None, compare. Good.

Could there be a case where `starts[i] == ends[j]` and we choose ends as x (else branch). Doesn't matter. Then inner while processes both. Good.

Micro-optimization: Instead of inner while comparing `starts[i] == x`, we can use `while i < n and starts[i] == x: i += 1`. This is okay. But Python list indexing each time. Could use local `st = starts; en = ends`. Already local.

Could use `bisect_right` to find group end: `i = bisect_right(starts, x, i)` and `j = bisect_left(ends, x, j)`? That would be C but log per unique event, too slow if many unique (400k*18). Inner while total linear better.

Could use `itertools.groupby`? slower.

Potential issue: If many duplicate event times, inner while loops many increments. Total increments 400k. Good.

Let's consider using a single events list of encoded integers to sort? For max_overlap, could encode delta in low bits? Times up to 1e9, need delta. Tuple sort maybe slower. Two lists better.

Now, let's think about CPython specifics: `bisect` module imports C functions if available. In Python 3.10, `bisect` is Python module that imports `_bisect` and overwrites. So `bisect_right` is C. Good.

Could use `from bisect import bisect_left, bisect_right` at top.

Now, code style:
```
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

    while i < n or j < n:
        if i < n:
            next_start = starts[i]
        else:
            next_start = None
        if j < n:
            next_end = ends[j]
        else:
            next_end = None

        if next_start is None:
            x = next_end
        elif next_end is None:
            x = next_start
        elif next_start < next_end:
            x = next_start
        else:
            x = next_end

        i0 = i
        while i < n and starts[i] == x:
            i += 1
        j0 = j
        while j < n and ends[j] == x:
            j += 1

        active += (i - i0) - (j - j0)
        if active > best:
            best = active
            best_time = x

    return (best, best_time)
```

This is correct. But can we simplify next time selection to avoid None checks each loop? Use sentinel `INF = 10**20` (times up to 1e9, so safe). Then:
```
INF = 10**20
while i < n or j < n:
    x = starts[i] if i < n else INF
    y = ends[j] if j < n else INF
    if x < y:
        x = x
    else:
        x = y
    ...
```
But if x==y, choose y. Fine. This uses two conditional expressions and comparison. Might be faster than None branches? Maybe. `INF` int large. If both INF? loop false. If one INF, min works. Use `if x < y: pass else: x = y`. But if x==y, x remains x (start) or y? doesn't matter. Code:
```
INF = 10**20
while i < n or j < n:
    x = starts[i] if i < n else INF
    y = ends[j] if j < n else INF
    if y < x:
        x = y
    i0 = i
    while i < n and starts[i] == x: i += 1
    j0 = j
    while j < n and ends[j] == x: j += 1
    active += (i - i0) - (j - j0)
    if active > best: ...
```
This is simpler and likely faster. Since times <=1e9, INF=10**20 safe. If constraints maybe -1e9 to 1e9. Good. If both lists exhausted? loop not entered. If one exhausted, x or y INF, min picks real. If real could be > INF? no. Use `float('inf')`? Comparing int to float okay but maybe slower and potential precision? Use int INF.

Could use `while i < n or j < n:` and inside `x = starts[i] if i < n else INF; y = ends[j] if j < n else INF; if y < x: x = y`. Good.

Potential issue: If `x` is INF because both exhausted? not possible. If one list exhausted and other has value > INF? no.

This avoids None. Let's use INF.

Can we further optimize by processing groups using `while` and local variables. Good.

Could we combine building starts/ends for both functions? They are separate calls, no shared state. Fine.

Now, think about if `bookings` is not a list but any iterable? Type says list. Our one-pass works for iterable too, but if generator, fine. If list, okay.

Potential hidden tests: large all zero-length. count_active returns zeros without sorting. max returns (0,None). Good.

Potential hidden tests: negative times. INF positive, min works. If all times negative, x negative. Good.

Potential hidden tests: queries empty. count_active: if starts not empty, list comprehension over empty returns []. If starts empty, `[0]*0` returns []. Good.

Potential hidden tests: bookings empty. count_active: starts empty, return zeros. max: n=0 return. Good.

Potential hidden tests: max with one interval [ -10^9, 10^9]. best_time -10^9. Good.

Now, let's consider if `max_overlap` should return earliest time at which maximum is reached, but if maximum is reached over an interval that starts at an end time? Example: intervals [0,10), [10,20), [10,20). Max 2 at 10. Our x=10 active after =2, update. Good. If max 1, earliest 0. Good.

What about intervals [0,5), [5,10), [5,10), [0,10). Max 2 at 0? At 0 active 2 ([0,5),[0,10)); at 5 active 3? Wait [5,10) two + [0,10) =3. So max 3 at 5. Our x=0 active2 best0; x=5 starts2 ends1 active3 best5. Good.

Now, could active count after processing x be lower than before, but best not set because best initial 0 and active negative? no.

Let's think about proof for count_active with filtered zero-length. For valid intervals, active = #starts <= t - #ends <= t. Since each interval contributes 1 if start<=t and 0 if end<=t? Actually for valid interval, indicator(start <= t < end) = 1_{start <= t} - 1_{end <= t}. Because if t < start: 0-0=0; if start <= t < end:1-0=1; if t >= end:1-1=0. Sum. Good.

Now, possible performance issue: In count_active, list comprehension captures `starts` and `ends` local, `br`, `bl`. Good. But `br(starts, t)` passes list each time. Could bind `starts_local = starts` no need.

Could use `map`? no.

Could use `array('q')`? no.

Now, let's consider if using `bisect_left` on ends for each query is correct for negative and duplicates. Yes.

Alternative for count_active: sort queries and sweep could avoid 400k bisect calls but requires preserving order. Let's evaluate if bisect might be too slow for 2 sec? 200k queries, 400k bisect. In CPython, 400k bisect on list of 200k ints maybe around 0.25-0.4 seconds? Let's approximate: A bisect call does ~18 iterations, each iteration C-level list access and PyObject_RichCompareBool. 7.2M comparisons. Python int comparison in C is fast but PyObject overhead. 7.2M maybe 0.3-0.5s. Function call overhead 400k maybe 0.05s. List comprehension 200k maybe 0.02. Sorting 0.1. Total <1. Good.

max_overlap: sorting two lists 0.1, sweep 400k increments and outer maybe 400k. Python while 800k maybe 0.1-0.2. Total <1. Good.

But if both functions called separately on max inputs, each under 2. Good.

Could there be a requirement that each function must finish under 2 seconds for largest inputs, maybe in same process with memory? fine.

Now, let's think about possible issue with `from __future__ import annotations` and `int | None` in Python 3.9: It's okay because annotation not evaluated. But the function return annotation `tuple[int, int | None]` is a string. However, if someone uses `typing.get_type_hints`, it may fail in 3.9 because `int | None` not supported? But not relevant. If we want maximum compatibility, avoid PEP604 by using `Optional[int]` from typing. But prompt uses `int | None`. Standard library only. Could use:
```
from typing import Optional
def max_overlap(...) -> tuple[int, Optional[int]]:
```
But `tuple[int, Optional[int]]` requires Python 3.9. With future, okay in 3.7? `tuple` generic in annotation string not evaluated. But if get_type_hints, needs 3.9. Prompt likely 3.10. Use prompt syntax.

Maybe no future needed. But including future is safe. Some online judges use Python 3.11. Fine.

Now, check if code block only. final should be:
```python
from __future__ import annotations

from bisect import bisect_left, bisect_right
...
```
No extra text.

Let's consider if there is any issue with `list[tuple[int, int]]` in Python 3.10 without future? fine. With future, fine.

Now, let's think about edge cases in max_overlap with duplicate starts/ends and active update. Suppose at x, active before = 0, ends at x? impossible for valid intervals because end > start, but if there are intervals ending at x and no active? Could happen if all intervals zero-length excluded, no. If an interval ends at x, it started earlier, so active before >=1. Good.

Suppose multiple events at same x, active after computed by delta. We update best if active > best. But what if active before x was best and active after x also best, and best_time not set? best initial 0, active before cannot be >0 before first event. If best was set earlier, no need. If active after equals best but best_time None? only if best=0 and active=0, but we only update if > best, so best_time remains None. If all intervals valid, best will become >0 at first start. Good.

Now, could maximum be 0 even with valid intervals? No, valid interval covers its start, so max >=1. Unless start<end but no integer time? If times are integers and start/end integers, start is integer and covered. If continuous, also. Good.

Now, let's think about if `bookings` contains tuples with `start` and `end` as bool? bool is int subclass, fine.

Potential micro-optimization for building lists: Use `starts = [0] * len(bookings)`? But need filter. Append fine.

Could use `starts = []` and `ends = []`; if bookings is list of tuples, we can do:
```
starts = [s for s, e in bookings if s < e]
ends = [e for s, e in bookings if s < e]
```
This iterates twice but list comprehensions are faster than Python for loop with append? Let's compare. Two list comprehensions each 200k, total 400k iterations in C-ish? List comprehension loop is Python bytecode but optimized. One for loop with append 200k iterations and two append calls. Which is faster? List comprehension may be faster per iteration but double iteration. For 200k, both fine. One-pass append avoids double unpacking. But append method calls overhead. List comprehension has no method call, just LIST_APPEND. It may be faster even twice. Let's estimate: one-pass: 200k loop, branch, two method calls (C) maybe 0.03-0.05. Two comprehensions: 400k loop, branch, LIST_APPEND, maybe 0.04. Similar. One-pass ensures starts/ends same length. Use one-pass.

Could use `starts = []; ends = []; for s,e in bookings: if s<e: starts.append(s); ends.append(e)` without local append? Local append faster. Good.

Potential issue: If `bookings` is huge, local append method lookup once. Good.

Now, let's consider if we can reuse sorted starts/ends for max_overlap from count_active? No, separate functions.

Now, let's think about possible alternative for max_overlap using `bisect` to find max? Could binary search max count and earliest? Not needed.

Now, let's verify with random brute force mentally or maybe write small tests in analysis. We can't run code, but can reason.

Random:
bookings = [(1,2),(2,3),(1,3)]
count queries [0,1,2,3,4]
starts [1,1,2], ends [2,3,3]
t0:0-0=0
t1: br=2, bl=0 =>2 ( [1,2],[1,3])
t2: br=3, bl=1 (ends<=2: [2]) =>2 ([2,3],[1,3])
t3: br=3, bl=3 =>0
Good.
max: x=1 active2 best1; x=2 starts1 ends1 active2 no; x=3 ends2 active0. Return (2,1). Brute: t1 2, t2 2, earliest1. Good.

bookings = [(1,5),(2,3),(3,4)]
t2: [1,5],[2,3]=2; t3: [1,5],[3,4]=2; max2 earliest2? At t1:1, t2:2, t3:2. Our sweep: x1 active1 best1; x2 starts1 ends0 active2 best2; x3 starts1 ends1 active2; x5 ends1 active0. Return2. Good.

Now, consider if max occurs at time that is not a start? Could active be max over interval after an end? Active only decreases at ends, so no new max. If active constant from previous start, earliest previous start. Good.

Now, let's think about if times can be large negative and INF=10**20. If constraints -10^9 to 10^9, safe. If hidden larger up to 10^18? 10**20 still safe. If arbitrary Python int >10**20? Problem says between -1e9 and 1e9. Good. Could use `float('inf')` to be safe for any int, but comparing int to float for huge ints may convert? Python compares int and float by value, but for huge ints maybe okay but slower. Use `None` sentinel to be fully safe. But constraints known. Which is better? None sentinel avoids assumption. But None branches maybe slightly slower. Could use `INF = 10**30` to be safer. Times up to 1e9, 10**30 fine. Use `10**30` maybe. But if hidden times up to 10^100? no. Use None for correctness independent of constraints. Performance difference negligible. But None sentinel with `is None` branches maybe okay. Let's choose robust None? The problem states limits, so INF fine. Simpler code with INF. But if `x` and `y` both INF? no. If one list exhausted, x=INF, y=real. If real could be > INF? no. Use `INF = 10**20` or `10**30`. I'd use `INF = 10**20` given constraints. But to be safe, `INF = float('inf')`? Let's examine int-float comparison: Python 3 uses rich compare, for int vs float, if int too large to convert? It handles correctly. But each comparison with float may be slower. Use int INF.

Could use `INF = 10**19`? max 1e9, so 10**18 enough. Use `10**20`.

Now, potential bug: In max_overlap, if `x` is INF because both i and j == n? loop condition false. If one list exhausted and the other has value equal to INF? impossible. Good.

Now, let's think about if `active` can be computed as `active += i - i0 - (j - j0)`. Good.

Could we avoid `i0`, `j0` by counting with `while` and increment active directly? For starts: `while i<n and starts[i]==x: i+=1; active+=1`; for ends: `while j<n and ends[j]==x: j+=1; active-=1`. This may be simpler and maybe faster? It updates active per event, total 400k active increments. Current computes counts and one active update per unique event. If many duplicates, current fewer active ops. If all unique, same number of active ops? Current: inner while increments i/j, then one active += count diff. Direct: active +=1/-1 per event. Current likely faster for duplicates, similar for unique. Keep current.

Could use `while i < n and starts[i] == x: i += 1` but if x is INF and i==n, condition short-circuits. Good.

Now, let's consider if sorting starts and ends separately for max_overlap could be replaced by sorting events as pairs of (time, delta) and using `events.sort()`. Tuple sort in C but compares tuples, maybe slower and memory. Two lists better.

Now, let's think about if `count_active` can be optimized by using `bisect_right` for starts and `bisect_left` for ends. Could use `bisect_right(ends, t-1)`? Since integer times, ends <= t equivalent ends < t+1. `bisect_left(ends, t)` is fine. If t = -10^9, t-1 okay but no need.

Now, potential issue with `bisect_left` on ends: If end == t, not active. Good. If we used `bisect_right(ends, t)` would be wrong. Good.

Now, let's think about if queries can be unhashable? ints. fine.

Now, final answer should be one code block. Ensure no trailing explanation.

But before final, let's consider if there are any hidden performance traps with Python's `list.sort()` on ints with negative values. fine.

Could use `sys.setrecursionlimit`? no.

Now, let's think about possible requirement "Standard library only." We use bisect, future. fine.

Now, let's consider if module saved as solution.py should not have top-level code besides imports/functions. fine.

Now, let's maybe refine code for speed:

```
from __future__ import annotations
from bisect import bisect_left, bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    starts = []
    ends = []
    s_append = starts.append
    e_append = ends.append
    for s, e in bookings:
        if s < e:
            s_append(s)
            e_append(e)
    if not starts:
        return [0] * len(queries)
    starts.sort()
    ends.sort()
    br = bisect_right
    bl = bisect_left
    st = starts
    en = ends
    return [br(st, t) - bl(en, t) for t in queries]
```
Binding st/en maybe not needed but local. In list comprehension, `starts` is local already. But `br` and `bl` local. Good.

For max:
```
def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    starts = []
    ends = []
    s_append = starts.append
    e_append = ends.append
    for s, e in bookings:
        if s < e:
            s_append(s)
            e_append(e)
    n = len(starts)
    if n == 0:
        return (0, None)
    starts.sort()
    ends.sort()
    i = j = 0
    active = best = 0
    best_time = None
    INF = 10**20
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

Could `active += (i - i0) - (j - j0)` be negative? no. But if x is an end time only, active decreases. Good.

Potential micro-optimization: Since `n` same for starts and ends, use `n` for both. Good.

Could use `while i < n or j < n:` but inside `x = st[i] if i < n else INF` does two bounds checks. Fine.

Could use `while i < n and j < n:` then handle remaining? Might be faster? Let's explore.

We can process while both pointers not exhausted, then if one remains, process rest. But need max update. For remaining starts only (if i<n, j==n), active will increase at each start; max may update at first remaining start? Actually if ends exhausted, all remaining events are starts. Active will increase; maximum will be at last start? Wait if no more ends, active increases with each start. The maximum after processing all remaining starts is at the last start time (largest start), not first. But earliest time at which that maximum is reached is the last start (since active increases stepwise). We could process groups. If starts remain, active will increase by count at each start; best updates at each group if active > best. The final max at last start. If ends remain, active decreases, no new max. So after both loop, if i<n, we could just process remaining starts groups and update. But simpler unified loop fine.

Could optimize by using `while i < n and j < n:` and then if i<n process starts. But unified loop with INF okay.

Potential issue: If `x` is INF and `st[i] == x`? i==n so short-circuit. Good.

Now, let's think about if `best_time` should be `int` not `None`. We set x int. Good.

Now, let's consider if `max_overlap` can be implemented using `count_active`? no.

Now, let's think about if there is any requirement to handle `bookings` as list of lists not tuples? Type tuple but could be list. Unpacking works.

Now, let's consider if there is a possibility of TLE due to Python function call overhead in count_active list comprehension calling `br` and `bl` 400k times. Could we do a sweep over sorted queries to reduce C calls? Let's analyze alternative in case bisect is slower.

Alternative count_active:
- Build sorted starts, ends.
- Sort queries with indices: `order = sorted(range(len(queries)), key=queries.__getitem__)` or `indexed = sorted(enumerate(queries), key=lambda x: x[1])`. Sorting 200k tuples maybe slower. Then sweep pointers over starts/ends and fill answers. Complexity O(q log q + n). Sorting queries in Python with key maybe ~0.1-0.2s, sweep 200k Python loops. Might be comparable. But preserving order requires list of tuples or indices. Memory more. Bisect simpler and likely fast.

Could use `numpy`? no.

Could use `bisect` in a for loop instead of list comprehension? List comprehension faster.

Could use `map` with a custom function? slower.

Now, let's think about if `bisect_right` and `bisect_left` can take `lo`/`hi`? no need.

Now, potential hidden issue: The times are integers between -10^9 and 10^9, but queries maybe not? likely same. Bisect works any comparable.

Now, let's consider if `start <= end` assumed, but if not, our filter `s < e` would ignore invalid. fine.

Now, let's think about if `max_overlap` should consider time `t` as integer only, and if interval [0,0) covers nothing. We exclude. Good.

Now, let's maybe produce a proof in final? User requested only code block. So no proof.

Need ensure final answer exactly one Python code block containing complete file, nothing else. So final:
```python
...
```

Before final, let's double-check syntax with future annotations and PEP604. In Python 3.10, `from __future__ import annotations` okay. In Python 3.7, `list[tuple[int, int]]` in annotation string okay, but `tuple[int, int]` inside string? It's just string, no evaluation. However, the parser must accept `list[tuple[int, int]]` syntax? Python 3.7 parser accepts subscripting? Yes, `list[int]` is syntactically valid (subscript expression) even if runtime fails. `int | None` is syntactically valid (binary or) in 3.7. So okay.

But if using `from __future__ import annotations`, annotations are not evaluated, but the function signature still has `list[tuple[int, int]]` as an expression in source; parser okay. Good.

Now, let's think about if online judge uses Python 3.8 and doesn't support `from __future__`? It does. Good.

Now, potential issue: `tuple[int, int | None]` with future in Python 3.8: annotation string is `'tuple[int, int | None]'`. If something evaluates it with `eval` in 3.8, `int | None` fails. But not typical. If we want avoid, use `Optional[int]`. But prompt explicitly uses `int | None`. I think okay.

Could remove annotations entirely to avoid compatibility. But prompt likely expects. We can keep.

Now, let's consider if `max_overlap` return type `tuple[int, int | None]` but we return `(0, None)`. Good.

Now, let's think about if there is a more efficient way for max_overlap using `bisect` to find maximum via binary search? Not needed.

Now, let's examine possible bug in max_overlap with simultaneous start/end and best update: We update after processing both. Suppose active before x = 1, best=1 time earlier. At x, ends=1, starts=2, active after=2. Update x. Good. Suppose active before x = 2, best=2 earlier. At x, ends=2, starts=3, active after=3. Update x. Good. Suppose active before x = 3, best=3 earlier. At x, ends=1, starts=1, active after=3. No update. Earliest remains earlier. Good.

Now, let's think about if maximum can be reached at a time that is not an event due to integer times? Example intervals [0,2) and [1,3). Events 0,1,2,3. Max 2 at 1 (event). Good. If intervals [0,3) and [1,2). Max 2 at 1 (event). Good. Active changes only at events.

Now, let's consider if `count_active` with filtered zero-length and no starts returns zeros. If queries is a generator? Type list, but if generator, `len(queries)` fails. But type list. If we wanted robust, could do `return [0 for _ in queries]` but then consumes. Not needed.

Now, potential memory: `return [0] * len(queries)` creates list of references to int 0, fine.

Now, let's think about if `bookings` length 200k, but each tuple maybe large. fine.

Now, let's consider if using `10**20` INF could be compared to negative times, fine. If times can be 10**20 exactly? constraints no. If hidden time = 10**20 and list exhausted? If real time equals INF, and one list exhausted, x=INF (sentinel) and y=real INF, min picks y? If both real? If one exhausted and other real INF, x=INF, y=INF, if y < x false, x remains INF (sentinel) but same value. Inner while `st[i] == x` if i<n and st[i]=INF, processes. If i==n, no. If j<n and en[j]=INF, processes. So even if real equals INF, works as long as not both exhausted. If both have real INF and one exhausted? okay. If both exhausted loop false. So INF collision not fatal unless a real time > INF and list exhausted? If real > INF and other exhausted, sentinel INF < real, we would choose INF (sentinel) and inner while none? Let's see: i<n with st[i]=10**30, j==n, x=st[i]=10**30, y=INF=10**20, y<x so x=10**20. Then inner while i<n and st[i]==10**20 false, j false, active unchanged, loop infinite because i,j unchanged. So INF must be greater than any possible time. Constraints guarantee. To be fully robust, use None sentinel. Maybe better to avoid any assumption and infinite loop risk if hidden times >1e20. Problem states times between -1e9 and 1e9, so safe. But robust code with None avoids. Performance difference small. Let's use None sentinel to be safe? It adds branches but okay. Or use `INF = 10**30` still assumption. None is fully safe. Let's evaluate None version speed: outer up to 400k, each does two if checks for sentinel and branches. Fine. Use None for correctness beyond constraints. But code a bit longer. We can also use `INF = 10**30` and trust constraints. Since problem explicitly limits, INF is fine. But if a test has time 10**30? unlikely. To be safe, None.

None version:
```
while i < n or j < n:
    if i < n:
        x = st[i]
    else:
        x = None
    if j < n:
        y = en[j]
    else:
        y = None
    if x is None:
        x = y
    elif y is None:
        pass
    elif y < x:
        x = y
    ...
```
This has more branches. Could use `min` with key? no.

Alternative robust sentinel: use `float('inf')` which is greater than any finite int? In Python, float('inf') > any int, yes. Comparing int to float inf is safe and no assumption. But if times are huge ints, int vs float comparison handles. Performance maybe slightly slower but okay. Use `INF = float('inf')`. Then if real time is inf? times ints, no. If real time is huge, inf greater. Good. But comparing int to float in inner while? x may be float inf only when both exhausted? not processed. When one exhausted, x or y inf, min picks int. Then x is int. So inner comparisons int-int. The only int-float comparison is `if y < x` when one is inf. That's okay. Use `INF = float('inf')` robust. But some style avoid float. Could use `None`.

Given constraints, int INF simplest. I'll use `INF = 10**20` or `10**30`. Since times up to 1e9, `10**18` enough. Use `10**20`.

Now, let's think about if `max_overlap` can be further optimized by using `while i < n or j < n:` and `x = st[i] if i < n else INF; y = en[j] if j < n else INF; if y < x: x = y`. This is concise. Good.

Now, potential issue: If `x` is INF and `y` is INF? loop false. If one list exhausted and other has value > INF, infinite. constraints no.

Now, let's consider if `active` might be a Python int, best int. fine.

Now, let's think about if we should define a helper to build starts/ends to avoid code duplication? Could, but function call overhead not issue. But code duplication okay. Helper might be cleaner:
```
def _split(bookings):
    starts=[]; ends=[]; ...; return starts, ends
```
Then count_active and max_overlap call. But helper function call and local variables maybe fine. However, for performance, inlining in each function avoids extra call and allows local variables. Code duplication acceptable.

Now, let's think about if `bookings` can be modified? We don't.

Now, let's consider if there is any issue with using `list[tuple[int, int]]` in Python 3.10 with `from __future__` and `bisect` import. no.

Now, let's maybe write final code with comments? User asked complete file, nothing else. Comments okay but not needed. Could include minimal comments. But code block only.

Now, let's think about if the judge expects no `__future__`? fine.

Now, let's consider if `max_overlap` should return `(0, None)` if no booking covers any time, but what if bookings contain valid intervals but all have zero length? We exclude, return. Good.

Now, let's think about if `count_active` should count zero-length bookings as covering nothing. We exclude. Good.

Now, let's consider if there is a possibility of duplicate queries and using cache? Not needed.

Now, let's think about if `bisect_left` and `bisect_right` are imported correctly. In Python, `from bisect import bisect_left, bisect_right` gives C functions. Good.

Now, let's consider if there is a hidden requirement to not use `__future__` because standard library only? It's standard. fine.

Now, let's maybe test with a small brute force in head for random:
bookings = [(5,5),(1,4),(2,6)]
count queries [0,1,2,3,4,5,6]
starts [1,2], ends [4,6]
t0 0
t1 br1 bl0=1
t2 br2 bl0=2
t3 2
t4 br2 bl1=1
t5 1
t6 br2 bl2=0. Brute: [1,4) covers 1,2,3; [2,6) covers2,3,4,5. Good.
max: x1 active1 best1; x2 active2 best2; x4 active1; x6 active0. Return (2,2). Brute max at 2,3 earliest2. Good.

Now, let's think about if `max_overlap` with intervals [1,2), [2,3), [1,3) max 2 at 1? At t1: [1,2),[1,3)=2; t2: [2,3),[1,3)=2. earliest1. Sweep: x1 starts2 active2 best1; x2 starts1 ends1 active2; x3 ends1 active0. Good.

Now, potential issue: If there are many events at same time, inner while loops compare `st[i] == x`. Since x is int, fine. If x is INF float and i<n? only if real time inf? no.

Now, let's think about if using `10**20` creates a new int each function call? It's constant computed at runtime. Could define module-level `_INF = 10**20` to avoid recompute? negligible. But if module-level, fine. Use local for clarity.

Now, let's consider if `count_active` could be made faster by not filtering zero-length, because branch and append maybe slower than just list comprehensions? If zero-length rare, filtering branch overhead. But we need ends correspond. Could do:
```
starts = [s for s, e in bookings if s < e]
ends = [e for s, e in bookings if s < e]
```
This is two passes but list comprehension optimized. Which is faster? Let's think CPython: A for loop with append method calls: each iteration does unpack, compare, two method calls (C) and list append. List comprehension: each iteration does unpack, compare, LIST_APPEND. Two passes: double unpack/compare. If n=200k, difference small. One-pass likely okay. Keep one-pass.

Could use `starts = []; ends = []; for s,e in bookings: if s != e: ...` Since assume s<=e, `s != e` equivalent. `s < e` fine.

Now, let's think about if `bookings` is a list of tuples, iterating and unpacking is fast. Good.

Now, potential hidden issue: The functions may be called multiple times with same bookings; no caching. fine.

Now, let's consider if `max_overlap` can be computed using `count_active` at all start times? The max occurs at a start time. Could sort starts, for each unique start compute active via bisect, take max. That would be O(n log n) with up to 200k bisects, maybe okay. But sweep is O(n log n) sort + linear, better.

Now, let's think about if `max_overlap` earliest time could be found by sorting starts only and using bisect for each start? Need ends sorted. For each unique start ascending, active = bisect_right(starts, s) - bisect_left(ends, s). But bisect_right(starts,s) is count starts <=s, which we know as group index. Could sweep. Our algorithm good.

Now, let's consider if there is any issue with `active` after processing an end-only event becoming best if best was 0? Could active be 0 and best 0, no update. If all intervals zero-length, n=0 return. If valid intervals, first event must be start (min start < min end? Is it possible min end < min start? Since each end > its start, the minimum end could be less than some starts but not less than the minimum start? Example intervals [10,20], [0,5]. min start 0, min end 5. min start < min end. In general, the earliest event is a start, because the interval with earliest end has a start earlier than that end, so min start < min end. Thus first active positive. Good.

Now, let's think about if `max_overlap` with negative times and INF positive: min works. Good.

Now, let's consider if we should use `__slots__`? no.

Now, final code likely accepted.

But let's think deeper about performance of max_overlap sweep: Outer loop runs for each unique event time. In worst case, starts and ends all distinct and interleaved, up to 400k outer iterations. Each outer does two conditional expressions, one comparison, two inner while loops (each one iteration), two subtractions, one if. 400k Python iterations, fine. If all events same time, outer 1, inner 200k each, fine. Total inner increments 400k. So ~800k loop iterations. Good.

Could there be a worst-case where outer 400k and inner while condition checks extra: each inner while checks one false condition per outer, so additional 800k checks. Total ~1.6M, fine.

Now, count_active list comprehension 200k, each two C function calls. Good.

Now, let's think about if sorting two lists of 200k ints each in max_overlap and count_active separately if both called. Each function sorts. If both called in same test, total sorting 4 lists? count_active sorts starts/ends, max sorts starts/ends. Could be 4 sorts of 200k, still under 2 each? The requirement each function under 2 seconds for largest inputs, not combined. If combined, maybe 4 sorts ~0.4s, fine.

Now, potential memory if both called sequentially: previous lists freed? Python GC maybe. fine.

Now, let's consider if we can use `gc.disable()` for speed? Not necessary, and not standard? Could but no.

Now, let's think about if `bookings` contains 200k tuples, building starts/ends creates new lists. Memory ~200k*28*2 = 11MB plus list overhead ~3.2MB, fine.

Now, let's consider if `queries` contains 200k ints, returning list another ~7MB. fine.

Now, let's think about if there is any issue with using `len(queries)` if queries is a tuple? len works. If queries is a generator, fails. Type list. fine.

Now, let's maybe include type hints for local variables? no.

Now, final answer. Ensure code block language python. Nothing else.

Double-check syntax:
```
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
    INF = 10 ** 20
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

One subtle bug: If `x` is INF sentinel and `y` is real, `if y < x` sets x=y. Good. If `x` real and `y` INF, no. If both real and equal, x remains start value. Good.

But if `x` is INF and `y` is INF? loop false. Good.

Now, consider if `n` is length of starts, ends same length. Yes, we append both for each valid. Good.

Now, let's think about if `active` can be updated with `(i - i0) - (j - j0)` where `i0` and `j0` are ints. Good.

Now, potential issue: If `x` is INF because i==n, and j<n but en[j] > INF (if hidden huge), then y > x, x remains INF, inner while j<n and en[j]==INF false, infinite. But constraints. If we want robust, use None or float inf. Maybe use `INF = float('inf')` to avoid huge int issue. Let's decide. `float('inf')` is greater than any finite int, so robust for any finite int. Comparing int to float inf is okay. Use `INF = float('inf')`. Then if hidden time is `10**1000`, y < x true (finite int < inf), x becomes int. Good. If hidden time is `float('inf')`? times ints, no. If hidden time is `Decimal`? no. Use float inf robust. Performance: one comparison with float per outer when one list exhausted? Actually every outer if one pointer exhausted? In interleaved, both real until one exhausted. When one exhausted, remaining outer maybe up to 200k, each compares int < float inf. That's okay. But if both real, compares int < int. The `x` and `y` are ints. So only after one exhausted. Fine. Use `INF = float('inf')` to be safe. But some might frown mixing float with int? It's standard. Or use `None` fully robust. I think `float('inf')` is fine.

However, if times can be `10**1000`, comparing int to float inf: Python's int-float comparison for inf returns correctly without converting huge int? It likely checks inf. Good.

Use `INF = float('inf')`.

But if `x` is float inf and `st[i] == x`? i==n so short-circuit. If j<n and en[j] is int, en[j]==inf false. Good.

Now, if one list exhausted and the other has real value, x or y inf, min picks real. Good.

Let's use `INF = float('inf')` for robustness. But return best_time is int, not float, because x set to real. If no real? loop false. Good.

Now, potential issue: `if y < x` when x is int, y is float inf: false. When x is float inf, y int: true. Good.

Now, let's think about if using float inf could make `x` float in inner while if both lists exhausted? no. If one list exhausted and other real, x becomes real. If both real, x real. So inner while compares ints. Good.

Now, final code with float inf.

Could define `INF = float('inf')` at module level to avoid creating each call. But local fine. Maybe module-level `_INF = float('inf')`. Not necessary.

Now, let's consider if `from __future__ import annotations` plus `float('inf')` no issue.

Now, let's think about if there is any hidden test where `bookings` is a tuple of tuples, `len` not used. fine.

Now, let's consider if `count_active` can be optimized by using `starts = [start for start, end in bookings if start < end]` and `ends = [end for start, end in bookings if start < end]`. If we use one-pass append, local append method calls may be slower than list comprehension? Let's maybe benchmark mentally: CPython list comprehension is faster than for loop with append because LIST_APPEND opcode vs method call. But one-pass does 200k method calls (two per valid) = 400k method calls. List comprehensions do 400k LIST_APPEND (no method call) but 400k loop iterations. Method call overhead maybe significant. Which is faster? Let's estimate: 400k method calls ~0.04s? 400k extra loop iterations ~0.02s. Similar. One-pass also half unpack/compare. I think one-pass fine.

Could use `starts = []; ends = []; for s,e in bookings: if s<e: starts.append(s); ends.append(e)` without local append; method lookup each time slower. Local append good.

Could use `starts = [s for s, e in bookings if s < e]` then `ends = [e for s, e in bookings if s < e]` but if bookings is a generator, second pass fails. Type list, but one-pass more robust. Keep one-pass.

Now, let's think about if `bookings` is a list, we could use `starts = [s for s, e in bookings if s < e]` and `ends = [e for s, e in bookings if s < e]` and it might be faster. But one-pass robust. Performance requirement 2s, both fine.

Now, let's consider if `max_overlap` can use `starts.sort(); ends.sort()`; if n=0, skip. Good.

Now, let's think about if `count_active` with no valid bookings but queries large: returns `[0]*len(queries)`, fast. Good.

Now, potential issue: If `queries` is not a list but e.g. tuple, `len` works. If it's a generator, fails. Type list. fine.

Now, let's consider if we should handle `bookings` as None? no.

Now, final answer code block.

But before final, let's think if there is any alternative interpretation: "Bookings are half-open integer intervals `(start, end)`: a booking covers time `t` when `start <= t < end`." They use parentheses but define. Good.

"max_overlap(bookings): the maximum number of bookings covering a single time, and the earliest time at which that maximum is reached. If no booking covers any time, return (0, None)." Could "single time" mean any integer time, not necessarily endpoint. We handled.

Now, let's think about if maximum could be reached at time `end` of an interval and `start` of another, and earliest time maybe that time. We handle.

Now, let's consider if there is a possibility of active count max at time before first start due to zero-length? no.

Now, let's think about if `count_active` should include bookings with start==end? They cover nothing, formula with filter excludes. Good.

Now, let's consider if there is any issue with `bisect_left` on ends when ends list empty. If starts not empty, ends not empty because same length. If starts empty, we return. Good.

Now, let's think about if `max_overlap` with n>0 but ends list maybe empty? no.

Now, let's consider if `active` can be computed incorrectly if at same time starts and ends, because we add starts - ends. For half-open, active at time x = previous active - ends_at_x + starts_at_x. previous active is count covering [prev, x). Intervals ending at x were active before x, so subtract. Intervals starting at x not active before, add. Good.

Now, let's think about if there are intervals with start=end excluded. If included, at time x, previous active? zero-length would start and end same; delta 0. But if we processed ends before starts, active unchanged. Our delta 0. Could include, but max would not update. However, if all zero-length, active never >0. We could include and return best 0 None. But filtering saves. Good.

Now, let's consider if `max_overlap` should return earliest time as `int` even if x is `float('inf')`? no.

Now, let's think about if using `float('inf')` in `if y < x` when both are ints but one is bool? bool int, fine.

Now, final.

Wait: The developer instruction says "Ensure you finish all private analysis in thinker. Now final no analysis.

Let's produce final code block only.