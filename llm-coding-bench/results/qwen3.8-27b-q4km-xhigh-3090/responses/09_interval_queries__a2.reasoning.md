We need answer with code block only. Need design Python module solution.py with count_active and max_overlap efficient for 200k bookings/queries, times large. Need standard library only, CPython under 2s. Need careful performance.

We need implement:
- count_active(bookings, queries): for each query time, number of bookings covering t: start <= t < end. bookings half-open integer intervals. start<=end. start==end covers nothing.
- max_overlap(bookings): maximum number of bookings covering a single time, and earliest time at which max reached. If no booking covers any time return (0, None).

Limits 200k each. Need O((n+q) log n) maybe okay in Python? 200k log 200k ~ 3.6M operations. But Python overhead maybe okay under 2s if optimized. Need standard library.

Approaches:
1. Sort events: for count_active, sort starts and ends separately. For each query, active = bisect_right(starts, t) - bisect_left(ends, t). Because start <= t count starts <= t; end > t count ends <= t subtract. For zero-length start=end: start counted and end counted, cancels. Complexity O(n log n + q log n). Sorting 200k tuples? We can extract lists of ints. Use bisect module. For 200k queries, 2 bisects each ~ log2 200k 18 steps in C? bisect is Python loop? bisect module implemented in C? In CPython _bisect C accelerator, yes fast. Sorting ints fast. This likely under 2s.

For max_overlap: Need maximum active count and earliest time. Events: +1 at start, -1 at end. But half-open: at time t, active includes starts <= t and ends > t. Sweep sorted events. Need earliest time where max reached. We can sort events by time, with ends before starts? Let's reason. At a given time t, active count after processing all starts at t and removing ends at t? Since intervals [start,end) active at t if start <= t and end > t. At time t, intervals ending at t are not active; intervals starting at t are active. If we sweep increasing time, maintain active count for current time. At event time t, before applying events, active count is for times just before t (from previous segment). At t, we should remove ends at t and add starts at t. The active count at t after both is count covering t. For earliest max, we need consider times at event starts? Max can only change at event times. Since active count constant on intervals between event times. Earliest time where max reached will be some event time (a start time) or maybe -inf? If max=0 no booking covers any time. If any positive booking, max reached at some start time (or maybe at time before first start? active 0). So we can process events grouped by time: active += starts_at_t - ends_at_t? But order of ends and starts at same t: active at t = previous_active - ends_at_t + starts_at_t. Since previous_active includes intervals ending at t (active before t) and not intervals starting at t. So formula works. Need max and earliest time. If active after group > max, update max and time. What if active after group equals max and time earlier? Since processing increasing, first time max reached. But if max initially 0 and no positive, return (0,None). If active after group could be 0 at first time due zero-length only; max remains 0. Need ignore zero-length? They don't affect active after group (start and end same cancel). But if all zero-length, no booking covers any time. Return (0,None). If some positive, max >0.

Could implement max_overlap by sorting starts and ends separately and merging? Or events list of (time, delta) with delta +1 for start, -1 for end. Sort by time, but if same time, order doesn't matter if we group sum delta. Need group. Sorting 400k events tuples maybe memory/time. Alternative sort starts and ends lists and two-pointer merge. That may be faster and less memory? We already have starts/ends sorted for count_active. For max_overlap, can sort starts and ends separately (ints) and merge. Need compute active = starts_seen - ends_seen? At time t, active = #starts <= t - #ends <= t. We need max over t. The function changes at event times. Earliest time where max reached. We can merge sorted starts and ends. At each distinct event time t, update active by adding starts at t and subtracting ends at t. But active at t after both. Need process all events at t. We can do two pointers:
i=j=0; active=0; max=0; earliest=None
while i<n or j<m:
  next_t = min(starts[i] if i<n else inf, ends[j] if j<m else inf)
  while i<n and starts[i]==next_t: i++; active +=1
  while j<m and ends[j]==next_t: j++; active -=1
  if active > max: max=active; earliest=next_t
But careful: active after processing both. For zero-length at t, active unchanged. If active > max update. If active == max and earliest None? If max=0 and active=0, no. If max positive, earliest already set when first reached. Since increasing, no need update on equal.

But is it possible max reached at a time that is not an event time? Active constant between events, earliest time in that segment is previous event time? Suppose active becomes max after processing events at t, then for t < x < next_event, active same. Earliest is t. If active is max before first event? 0. If max positive, must be after some start event. So event time.

But need consider if max reached at time just before an end? Example interval [0,10), active 1 from 0 to 9 (integer times? Bookings cover integer t? It says integer intervals and query times integers. max_overlap: maximum number covering a single time, earliest time. Time likely integer? It says bookings are half-open integer intervals, covers time t when start <= t < end. Times integers. So single time integer. Active count for integer t. Between event times, if event times integers, there may be no integer times? But max over integer times. If active changes at start and end. Earliest integer time where max reached is a start time? Consider interval [0,1) active at t=0 only. Event time 0. Good. Consider active after processing end at t? Intervals ending at t not active at t, but active before t at t-1 maybe. If max occurred in segment (prev_event, t) and no start at prev_event? It would have become active at some earlier start. Earliest is that start. So event start.

But if times can be negative, fine.

Potential issue with merge formula active += starts - ends at same time. Suppose previous active includes intervals ending at t. At t, they should be removed. Intervals starting at t added. Formula active = prev - ends + starts. Good. But if we process starts then ends, active intermediate may be higher than actual at t and could falsely update max. So must group or process ends before starts? If process ends first then starts, intermediate after ends is lower, after starts actual. If update only after both, okay. If process starts first and update after both, okay. But if update after each event, wrong. We'll group.

Performance: For max_overlap, sorting starts and ends separately. Could reuse if count_active called? They are separate functions; no shared state. Need each function independent.

Could implement max_overlap using events with delta and sort? Sorting two lists of ints likely faster than sorting list of tuples? Yes. But need build starts and ends lists. For 200k, list comprehensions.

Potential optimization: filter zero-length? For max_overlap, zero-length intervals don't cover any time, but they appear as start and end same. In merge, they cancel at same time. They can cause extra event processing but okay. Could filter them out to reduce? If many zero-length, filtering helps. But building filtered lists maybe overhead. We can do starts = [s for s,e in bookings if s < e]; ends = [e for s,e in bookings if s < e]. This filters zero-length. For count_active, zero-length cancels; can include or filter. Filtering may reduce sort size but adds condition. For worst-case all non-zero, list comp with condition maybe slightly slower than two simple list comps? We need performance. For count_active, we can do starts = [b[0] for b in bookings]; ends = [b[1] for b in bookings]. Zero-length okay. For max_overlap, if all zero-length, sorting 200k and merge returns max 0. Fine. But if many zero-length, filtering could help. But condition overhead maybe not worth. Need under 2s. Let's estimate.

CPython 200k sorting ints ~0.05s? Actually sorting 200k ints maybe 0.03-0.05. List comp 0.01. Bisect 200k*2 C calls? Each bisect C loop? _bisect is C, but calls PyList_GetItem and compare Python ints. 400k bisects * 18 ~7.2M comparisons in C? Maybe 0.2-0.5s. Total maybe <1s. max_overlap merge Python while loops over 400k events, grouping. If many distinct times, 400k iterations, each with while inner. Python loop 400k okay ~0.05-0.1? But inner while total 400k. Maybe 0.2. Overall okay.

Need be careful with input types: list[tuple[int,int]] maybe large. Use local variables for speed.

count_active implementation options:
- Use bisect_right and bisect_left from bisect.
- For each q in queries: res.append(bisect_right(starts, q) - bisect_left(ends, q))
Could optimize by sorting queries? Alternative sweep queries sorted with events O(n log n + q log q) maybe maybe faster? Let's compare. For 200k queries, 400k bisects C. Sorting queries 200k and sweep events maybe Python loops over 400k. Which faster? Bisect likely okay. But need output in original order. Sorting queries with indices: sort 200k tuples (q, idx), then sweep starts/ends. Python sort tuples maybe slower. Bisect simpler.

Could use array? Not needed.

Potential issue: bisect_left(ends, q) counts ends <= q. For half-open, active = starts <= q - ends <= q. Correct. For q = end, not active. For q = start, active. Zero-length start=end: start counted, end counted, cancel.

max_overlap implementation details:
Need return tuple[int, int | None]. If no booking covers any time: if max == 0 return (0, None). But what if active max 0 but there are non-zero intervals? Impossible if any s<e, active at s >=1. Unless negative? no. So max==0 means no positive intervals.

Earliest time: Suppose multiple intervals start at same time, max reached there. Update. Suppose active after group equals current max but current max was reached earlier; no update. Suppose active after group less. Good.

But consider active can be max at a time that is an end time? Since intervals ending at t not active, active at t is after removing ends. If max was reached before t and remains until t-1, earliest earlier. If active after removing ends and adding starts at t equals max but max first reached at t? Could be if starts at t compensate ends, active same as previous max. But if max first reached at t, previous active < max, after group = max. That requires starts > ends. So t is start time. Good.

Could there be a booking with start=end and max=0; return None. Good.

Need maybe use sys.setrecursionlimit? no.

Potential performance of max_overlap merge:
Pseudo:
def max_overlap(bookings):
    starts = [s for s, e in bookings if s < e]
    ends = [e for s, e in bookings if s < e]
    if not starts: return (0, None)
    starts.sort(); ends.sort()
    n = len(starts); m = len(ends)
    i = j = 0
    active = 0
    max_active = 0
    earliest = None
    # local variables for speed
    while i < n or j < m:
        # get next time
        if i < n:
            st = starts[i]
        else:
            st = INF
        if j < m:
            en = ends[j]
        else:
            en = INF
        t = st if st < en else en
        # process all starts at t
        while i < n and starts[i] == t:
            i += 1; active += 1
        while j < m and ends[j] == t:
            j += 1; active -= 1
        if active > max_active:
            max_active = active; earliest = t
    return (max_active, earliest)

But if we filter s<e, starts and ends same length. Could use n = len(starts). But if filter, ends length same. If not filter, same length too. Filtering zero-length may reduce. But list comp with if s<e for both iterates bookings twice. Could do one pass building lists and filter:
starts=[]; ends=[]; append_s=starts.append; append_e=ends.append
for s,e in bookings:
    if s < e:
        append_s(s); append_e(e)
This is Python loop 200k, maybe slower than two list comprehensions? List comprehensions in C-ish faster. But two list comps with condition each iterate twice. Could do:
starts = [s for s, e in bookings if s < e]
ends = [e for s, e in bookings if s < e]
This iterates twice but list comp optimized. For 200k, fine. If no zero-length, condition overhead. Could just not filter: starts = [s for s,e in bookings]; ends = [e for s,e in bookings]. Then if all zero-length, max remains 0. But zero-length events cause active unchanged; however if there are zero-length at time before positive? no effect. If all zero-length, loop processes 200k distinct maybe. Fine. Filtering may reduce but double iteration. Which is faster? For worst-case non-zero, no filter faster. For all zero-length, no filter still okay. Under 2s, no filter likely okay. But zero-length can create active intermediate? We group, active unchanged. Good.

But if no filter, and all zero-length, max_active remains 0, earliest None. Return (0,None). Good.

Could optimize max_overlap using events sorted by time with delta? If we create list of (time, delta) and sort, then group. Sorting 400k tuples maybe slower and memory bigger. Two int lists better.

Alternative: Use difference map? Not for 200k large times. Sorting necessary.

Potential issue: max_overlap earliest time if maximum occurs at a time that is not integer? Problem says integer intervals and query times integers; max covering a single time likely integer time. If continuous time, earliest time would be start time as well (real). Same.

Need ensure type hints? Could include from __future__? Not necessary. Python 3.10 for int | None. The prompt says implement. We can use list[tuple[int,int]] type hints. Need code block only.

Let's think about performance deeply. 200k bookings, 200k queries. count_active with bisect:
```
from bisect import bisect_left, bisect_right

def count_active(bookings, queries):
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    br = bisect_right
    bl = bisect_left
    return [br(starts, q) - bl(ends, q) for q in queries]
```
List comprehension calls br/bl for each q. Function call overhead 400k. Could be okay. But maybe 2s tight? We can optimize by using local variables and maybe map? Not much.

Could sort queries and sweep to avoid 400k bisect calls? Let's benchmark mentally. 400k C function calls maybe ~0.1-0.2s? Actually Python function call to C builtin maybe ~50ns? No, ~100ns? 400k ~0.04s. Bisect loop in C with Python comparisons maybe more. Could be ~0.3s. Fine.

But list comprehension with two C calls and subtraction. Good.

Could use `bisect_right(starts, q)` and `bisect_left(ends, q)`. For q large, comparisons of Python ints. Fine.

Potential memory: starts/ends lists 200k each ~1.6MB each plus ints references; ints already in tuples? Actually list comp creates references to existing int objects? Tuple ints are objects; list stores pointers. Sorting rearranges pointers. Memory okay.

max_overlap merge performance: Python while loops with inner while. If all event times distinct, outer 400k, inner one each. That's 400k outer iterations, each does min comparisons, two while checks. 400k Python iterations okay ~0.05-0.1? Actually 400k loops maybe 0.05? In CPython 400k simple loops ~0.02-0.05? With operations maybe 0.2. Fine.

But if many events same time, inner loops total 400k, outer fewer. Good.

Could optimize max_overlap by using `itertools.merge`? Not needed.

Potential bug: If we don't filter zero-length, active after group at zero-length time unchanged. But if max_active initially 0 and active 0, no update. If later positive, update. Good.

But consider bookings = [(0,0), (0,1)]. starts [0,0], ends [0,1]. Merge:
i=0,j=0,t=0. process starts at 0: i=2 active=2. process ends at 0: j=1 active=1. active>0 max=1 earliest=0. Good. Actual at t=0: zero-length not active, (0,1) active =>1.
Bookings = [(0,1),(1,2)]. starts [0,1], ends [1,2]. t=0 active=1 max=1 earliest=0. t=1 process start active=2, end active=1. max=2 earliest=1. Actual at t=1: (0,1) not active, (1,2) active =>1? Wait half-open: (0,1) covers 0 only if integer; (1,2) covers 1. So active at 1 =1, not 2. Our formula: previous active after t=0 =1 (interval [0,1) active at 0). At t=1, starts at 1 +1, ends at 1 -1 => active remains 1. But I mistakenly active=2 then 1. max remains 1. Good. If we updated after starts before ends would false max 2. We group and update after both. Good.

Bookings = [(0,2),(1,3)]. t=0 active=1 max=1 e=0. t=1 starts +1 active=2, no ends => max=2 e=1. t=2 ends -1 active=1. t=3 ends -1 active=0. Good.

Bookings = [(0,1),(0,1)]. t=0 active=2 max=2 e=0. Good.

Bookings = [(0,0)] => t=0 starts +1 active=1, ends -1 active=0, max remains 0. Return (0,None). Good.

Bookings = [] => starts empty, ends empty. while false, max=0 earliest=None. Return (0,None). Good.

Could max be negative? No if process ends before starts? We process starts then ends; active could temporarily high but final nonnegative. If at a time only ends (no starts), active decreases. Could active become negative if zero-length? No, because ends correspond to intervals started earlier or same. If same zero-length, starts processed first. If we process starts then ends, active never negative? Suppose interval [0,1), at t=1 active before=1, starts none, ends 1 =>0. Good. If malformed end before start? start<=end. Good.

Could process ends first then starts? For zero-length, active would go negative if no previous? e.g. [0,0], active 0, ends first -1, starts +1 =>0. Final okay but intermediate negative. We update after both, so okay. But starts first avoids negative. Good.

Need maybe use `INF = float('inf')`? Comparing int to float okay but maybe slower. Better avoid INF by checking. Outer loop:
```
while i < n or j < m:
    if i < n and (j == m or starts[i] < ends[j]):
        t = starts[i]
    else:
        t = ends[j]
```
But if starts[i] == ends[j], choose either; we process both. Use `<` not `<=` to avoid index error when j==m. Need handle.
```
while i < n or j < m:
    if i < n:
        if j < m and ends[j] < starts[i]:
            t = ends[j]
        else:
            t = starts[i]
    else:
        t = ends[j]
```
This avoids INF. Then process all starts == t and ends == t. If t from ends and no starts at t, starts while check false. Good.

Could optimize by using local list variables and length. Use `while i < n:` inner. Need update active. Python integer increments. Fine.

Alternative max_overlap using sorted events and `itertools.groupby`? Maybe slower.

Could use `array('q')`? Not needed.

Potential issue with type hint `list[tuple[int, int]]` requires Python 3.9+. `int | None` requires 3.10. Prompt uses that, okay.

Need final answer one Python code block containing complete file, nothing else. So no explanation.

Let's consider if there is a more efficient count_active using sweep that might be required under 2s? Let's analyze worst-case CPython. 200k bookings, 200k queries. Sorting two lists of 200k ints: Timsort O(n log n) in C, maybe 0.05s each. List comps 0.01 each. 200k queries list comp with 2 bisects: _bisect C function. Each bisect does ~18 iterations, each iteration PyObject_RichCompareBool? For ints, C compare. 7.2M comparisons. Could be ~0.2s? Function call overhead 400k ~0.04. Total maybe 0.5s. max_overlap if called separately: sort two lists 0.1, merge 400k Python loop maybe 0.2-0.4. Total if both tested separately under 2s. Good.

But if both functions in same test? They say each function must finish under 2 seconds for largest inputs. Separate.

Could there be hidden requirement to handle 200k bookings and queries in one call? count_active only. max_overlap only bookings. Fine.

Let's think about integer times and earliest time. If max is reached over an interval of integer times, earliest is the start time when active increased to max. Our sweep updates at event time after processing starts/ends. Suppose active reaches max at time t due to starts, but there are also ends at t. Actual active at t = prev - ends + starts. If this > prev max, update t. Good. Suppose active reaches max at time t due to no ends, starts. Good. Suppose active is max at time t but t is not a start, only an end? Then active at t lower than before, so if it's max, it was max before t, earliest earlier. Good.

What about negative times and sorting. Fine.

Potential micro-optimizations:
- In count_active, if not bookings: return [0]*len(queries). Avoid sorting empty and bisect. Could add.
- If not queries: return [].
- Use `res = [0] * len(queries)` and for loop? List comprehension faster.
- Bind `starts_local = starts`, etc.
```
def count_active(bookings, queries):
    if not bookings:
        return [0] * len(queries)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    br = bisect_right
    bl = bisect_left
    return [br(starts, q) - bl(ends, q) for q in queries]
```
If bookings all zero-length, still works. Could filter zero-length to reduce? If many zero-length, starts/ends include them; bisect still correct. Filtering would require condition and maybe reduce sort. But if all zero-length, count_active all zeros. We could detect? Not necessary.

But consider zero-length intervals: starts and ends lists include same values. For query q equal that value, br(starts,q) includes zero-length starts, bl(ends,q) includes zero-length ends, cancel. For q less/greater, both include or both exclude? If q < t, neither; if q >= t, both include. Since start=end=t, condition start <= q and end <= q both true for q>=t. Cancel. Good.

Could use `bisect_right(ends, q)`? No, need ends <= q. `bisect_left(ends, q)` returns first index >= q, count < q? Wait! Let's verify. `bisect_left(a, x)` returns insertion point before any existing entries equal to x. The number of elements < x is bisect_left. Number of elements <= x is bisect_right. We need subtract ends <= q because intervals with end <= q are not active. For end == q, not active, subtract. So need count ends <= q = bisect_right(ends, q), not bisect_left! I made a mistake. Let's recalc: active = #starts <= q - #ends <= q. #starts <= q = bisect_right(starts, q). #ends <= q = bisect_right(ends, q). If use bisect_left(ends, q), it counts ends < q, so intervals ending at q would be counted active incorrectly. Example booking (0,1), query 1: starts <=1 =1, ends <1 =0 => active 1, wrong. So must use bisect_right for ends too. Wait half-open start <= t < end. Intervals with end <= t inactive. So subtract ends <= t. Yes bisect_right. For starts, start <= t active, bisect_right. So both bisect_right. Important.

Let's test: (0,1), q=0: br(starts,0)=1, br(ends,0)=0 =>1. q=1: br(starts,1)=1, br(ends,1)=1 =>0. Good. Zero-length (0,0), q=0: br(starts,0)=1, br(ends,0)=1 =>0. q=-1:0-0=0. q=1:1-1=0. Good.

So count_active should use `bisect_right` for both. Or use `bisect_right(starts, q) - bisect_right(ends, q)`. Good catch.

Alternative formula: #starts <= q - #ends <= q. Yes.

Could use `bisect_right` only. Bind `br = bisect_right`. Return `[br(starts, q) - br(ends, q) for q in queries]`.

Now max_overlap sweep: active = #starts <= t - #ends <= t. At event time t after processing both. Our merge active increments starts and decrements ends. Good.

Let's think if max_overlap can be computed from sorted starts/ends with a simpler two-pointer that updates max at starts only? Since max can only increase at starts. We could process starts in order, for each start s, active = number of starts <= s - number of ends <= s. Need max over starts. Could for each start use bisect_right(ends, s) but O(n log n). Merge better.

Could compute max_overlap by sorting events with delta and using group. Our merge okay.

Potential issue: If we don't filter zero-length, active after group at zero-length time unchanged. But max could be reached at a time where only zero-length events occur? No, zero-length doesn't cover, active unchanged. If max positive reached earlier, earliest earlier. If max 0, return None. Good.

Let's consider if there are bookings with start=end and no positive, but active after group at t is 0. max_active 0, earliest None. Good.

Now performance of max_overlap merge with no filter: If all zero-length at distinct times, outer 200k, inner starts one, ends one. active goes 1 then 0 each. max remains 0. 200k loops. Fine.

Could optimize max_overlap by filtering zero-length to avoid active temporary and loops. But building filtered lists with list comp condition iterates twice. If all zero-length, starts empty, return immediately without sorting/merge. That could be faster. If non-zero, condition overhead. Which is better? We can do one pass to filter and build lists maybe okay. Let's evaluate. 200k Python loop with if and append maybe ~0.02-0.05s. Two list comps with condition maybe ~0.02 each? Actually list comp is faster than Python for loop. But two passes. Could do:
```
starts = []
ends = []
for s, e in bookings:
    if s < e:
        starts.append(s); ends.append(e)
```
This is one Python loop, append method lookups. Could bind append. Might be comparable. If no zero-length, does 200k appends. List comp `[s for s,e in bookings if s<e]` does 200k condition and append in C? List comp still Python bytecode but optimized. Two list comps do 400k condition checks. One loop does 200k condition checks and two appends. Might be faster. But Python for loop with two appends maybe slower than list comp. Need choose robust.

We can avoid filtering for simplicity and speed in non-zero worst-case. The worst-case for time likely all non-zero, so no filter best. Zero-length all is not worst for 2s? 200k loops okay. So no filter.

But max_overlap with no filter and all zero-length: active temporary 1, but we don't update max. However if there is a positive interval starting at same time as many zero-length, active after group correct. Good.

Potential bug in merge if starts and ends have same time and we choose t = starts[i] when ends[j] < starts[i] false. If ends[j] == starts[i], t=starts. Process all starts then all ends. Good. If ends[j] < starts[i], t=ends. Process starts while starts[i]==t false (since starts[i] > t), process ends. Good. If i==n, t=ends[j]. Good.

Let's write optimized merge:
```
def max_overlap(bookings):
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    if not starts:
        return (0, None)
    starts.sort()
    ends.sort()
    n = len(starts)
    i = j = 0
    active = 0
    best = 0
    best_time = None
    # local bindings
    s_list = starts
    e_list = ends
    while i < n or j < n:  # lengths equal
        if i < n:
            si = s_list[i]
            if j < n and e_list[j] < si:
                t = e_list[j]
            else:
                t = si
        else:
            t = e_list[j]
        while i < n and s_list[i] == t:
            i += 1
            active += 1
        while j < n and e_list[j] == t:
            j += 1
            active -= 1
        if active > best:
            best = active
            best_time = t
    return (best, best_time)
```
Lengths equal because one start/end per booking. If bookings empty, starts empty. Use n for both. Good.

Could active become best at time t where active=0? best initial 0, condition > so no. If all zero-length, best_time None. Good.

But consider if best positive and later active > best at a time t that is only an end? Impossible active decreases at end-only time. But if there are starts and ends, t may be both. Good.

Could best_time be a time where active after group > best but no booking actually covers t? If active >0, there is at least one interval covering t. Because active = #starts <=t - #ends <=t. If positive, some start <=t with end >t. Good.

Now, is earliest time always the first time active > best? Since best increases only. Suppose best=2 reached at t=5. Later active=3 at t=10, update. If active=3 also at t=7? It would have updated at 7 first. Good. If active=3 at t=5 and t=6, update at 5. Good.

Potential issue with integer times and half-open: If interval [0,1) and [1,2), max=1 earliest 0. Our sweep: t=0 active=1 best=1 e=0; t=1 active remains 1 (start+end) not >; t=2 active=0. Good.

Now, could max_overlap be computed more simply by sorting starts and ends and using `for s in starts:`? Since max only increases at starts, we can process starts sorted and maintain ends pointer. For each start s (grouped), active = i - j? Let's derive: Sort starts, ends. For each distinct start time s, before processing starts at s, active_prev = #starts < s - #ends < s? At time s, active = #starts <=s - #ends <=s. We can update j to ends <=s. But need process ends at s too. Could iterate over starts only, but if max occurs at time with no start? no. So only start times. For each start group, advance end pointer while ends[j] <= s, active = i - j? If i is count starts <=s, j count ends <=s. Then active = i - j. This might be simpler and fewer outer iterations (only distinct start times, <=n). But need advance ends for each start. Pseudo:
```
starts.sort(); ends.sort()
i=0; j=0; best=0; best_time=None
while i<n:
    t = starts[i]
    # advance i to next start? count starts <=t
    while i<n and starts[i]==t: i+=1
    while j<n and ends[j] <= t: j+=1
    active = i - j
    if active > best: best=active; best_time=t
```
Is this correct? At time t, active = #starts <=t - #ends <=t. i after group = #starts <=t. j after ends <=t = #ends <=t. Yes. This processes only start times. But what if maximum occurs at a time that is not a start? We argued no for positive max. But consider active can be max over interval after a start and before an end; earliest is start. So start times suffice. This avoids processing end-only times. It also naturally handles zero-length: at t zero-length start group, i includes zero-length starts, j includes zero-length ends <=t, active unchanged. If all zero-length, active 0. Good.

This may be faster: outer distinct start times, inner total n starts + n ends. But uses `ends[j] <= t` while. Need be careful: If there are end times less than next start, j advances. Good.

Let's test with [0,1), [1,2): starts [0,1], ends [1,2]. i=0,t=0, i->1, j while ends<=0 none, active=1 best=1 e=0. i=1,t=1, i->2, j while ends<=1: j=1, active=2-1=1 not >. Good.
[0,2),[1,3): starts [0,1], ends [2,3]. t=0 i=1 j=0 active=1 best0; t=1 i=2 j=0 active=2 best1; done. Good.
[0,1),[0,1): starts [0,0], ends [1,1]. t=0 i=2 j=0 active=2 best. Good.
[0,0],[0,1]: starts [0,0], ends [0,1]. t=0 i=2, j while ends<=0: j=1, active=1 best. Good.
All zero: starts [0,0], ends [0,0]. t=0 i=2, j=2, active=0. best None. Good.

This start-only sweep is simpler and likely faster because outer only starts (<=200k) not all events (<=400k). But it processes ends <= t, which may include ends at times after some starts? It uses sorted ends. Correct.

Can we further optimize by not grouping starts? We need earliest time. If we iterate each start individually, active = i - j after advancing ends <= start. For duplicate starts, active same; first duplicate earliest. Could do:
```
i=0; j=0; best=0; best_time=None
while i<n:
    t = starts[i]
    # advance j to ends <= t
    while j<n and ends[j] <= t: j += 1
    # active after including this start? If we increment i one by one:
    i += 1
    active = i - j
    if active > best: best=active; best_time=t
```
But for duplicate starts, after first duplicate active maybe lower than after all duplicates; max reached after all duplicates at same time. If update per start, after last duplicate active correct. Earliest time same. But if we update after each start, for duplicate group, best may update at same t multiple times; okay. However if there are ends at same t, j advanced before processing starts at t. For first start at t, active = count starts <=t processed so far (maybe 1) - ends <=t. But actual active at t includes all starts at t. If we update after each start, after last start at t active correct. Since best condition >, it will update at last start if max. best_time t. Good. But if there are multiple starts at t and max reached only after all, update at t. Fine. This avoids inner while for starts grouping, but outer n (200k) instead of distinct starts. Still okay. But need ensure j advanced for each start; if duplicate t, while ends <=t already done, no extra. Active = i - j. This is very simple:
```
starts.sort(); ends.sort()
i = 0; j = 0; best = 0; best_time = None
while i < n:
    t = starts[i]
    while j < n and ends[j] <= t:
        j += 1
    i += 1
    active = i - j
    if active > best:
        best = active; best_time = t
return (best, best_time)
```
Is this correct? Let's test with starts [0,1], ends [1,2]. i=0 t=0, j=0, i=1 active=1 best=1 e=0. i=1 t=1, while ends[0]<=1 j=1, i=2 active=1. Good.
With starts [0,0,1], ends [0,2,2] (zero-length at 0, [0,2), [1,2)). Actual: t=0 active 1, t=1 active 2. Algorithm: i0 t0, while ends<=0 j=1, i=1 active=0? i=1,j=1 active=0. i1 t0, j=1, i=2 active=1 best=1 e=0. i2 t1, while ends<=1? ends[1]=2 no, i=3 active=2 best=2 e=1. Good. It updated at second zero? Actually first start zero-length active 0, second start positive active 1. Good.
With starts [0,0], ends [0,0] all zero: i0 t0 j->1 i1 active0; i1 t0 j->2 i2 active0. best None. Good.
With starts [0,1,1], ends [1,2,2] ( [0,1), [1,2), [1,2) ). Actual t=0 active1, t=1 active2. Algorithm: i0 t0 j0 i1 active1 best0; i1 t1 while ends<=1 j1 i2 active1; i2 t1 j1 i3 active2 best1. Good.

But is it always sufficient to consider each start after incrementing i one by one? The active count at time t after all starts at t is i_total - j. If we update after each start, the maximum within the group occurs after the last start in the group (since active increases by 1 each start, j fixed). So best_time t. Good. If there are ends at t, j advanced before any starts at t, so active after k starts = k - ends_at_t + previous_active. Actual after all starts. Max after last. Good.

This algorithm processes n starts, and j advances n ends total. Outer n=200k, inner total 200k. Very efficient. It does not need grouping starts. It also naturally returns earliest time? Suppose best is reached at time t after last start in group. We update at that iteration. If best was already reached earlier, no update. If best reached at t, first time active > best is at last start of group. best_time t. Good.

Could there be a case where active > best at a start time t, but actual earliest time where max is reached is earlier than t because active was already that high before t? If active > best, best was lower, so not earlier. If active == best, no update. Good.

This start-only algorithm relies on max only at start times. True for positive max. Let's prove: active(t) = S(t)-E(t), step function that changes at starts (+) and ends (-). It can only increase at start times. The maximum over all t is max over start times (or 0). Earliest time of maximum: if maximum M>0, let t* be earliest time with active=M. Since active can only increase to M at a start time (or be M from earlier). If t* not a start, active(t*)=active(prev_event) and prev_event < t* also M, contradiction earliest. Thus t* is a start time. Good.

This algorithm may be faster than event merge. Let's consider if it handles negative times and large. Yes.

Potential issue: `while j < n and ends[j] <= t: j += 1` for each start. If many starts with same t, the while condition checked each time but j not advancing after first. 200k checks. Fine. Could group starts to avoid repeated checks, but not necessary. However if all starts same t and ends all >t, outer 200k, each does while check false, i increment, active, if. 200k loops. Fine. Grouping would reduce to 1 outer but inner 200k starts. Similar.

Could optimize by grouping starts and ends? Maybe not needed. But start-only per-start loop has 200k iterations, each with Python while condition. Good.

Let's compare to event merge: 400k outer worst. Start-only better.

Can we compute max_overlap using `for i, t in enumerate(starts, 1):`? Need advance j. Use while. Could use `bisect_right(ends, t)` for each start? O(n log n) maybe slower. Merge pointer best.

Implementation:
```
def max_overlap(bookings):
    if not bookings:
        return (0, None)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    n = len(starts)
    i = 0
    j = 0
    best = 0
    best_time = None
    # local bindings
    s = starts
    e = ends
    while i < n:
        t = s[i]
        while j < n and e[j] <= t:
            j += 1
        i += 1
        active = i - j
        if active > best:
            best = active
            best_time = t
    return (best, best_time)
```
Need verify active = i - j where i is count of starts processed (<= current t), j count of ends <= current t. Since starts sorted, after processing i starts, all starts processed have time <= t (because current t is s[i-1], and previous starts <= t). Yes. Ends processed <= t. Good.

But wait: If there are starts with time less than current t that were processed, and ends with time less than current t that were not processed? The while advances j to all ends <= t, so yes.

Let's test a tricky case: starts [0, 10], ends [5, 10]. Bookings [0,5), [10,10] zero? Actually ends 5 and 10. At t=0 active1. At t=10: zero-length start and end? If booking [10,10], active at 10 0. Algorithm: i0 t0 j0 active1 best1. i1 t10 while e[0]=5<=10 j1; e[1]=10<=10 j2; i2 active=0. Good.
If booking [0,10], [10,20]: starts [0,10], ends [10,20]. t0 active1 best; t10 j1 i2 active1. Good.

What if end time is less than first start? Impossible start<=end for each, but globally an end can be less than a later start. j advances as needed.

Now, is `active = i - j` always nonnegative? At any t, #starts <=t >= #ends <=t? For valid intervals start<=end, for any t, number of ends <=t can exceed number of starts <=t? Example interval [0,10], t=5: starts<=5=1, ends<=5=0. t=10: starts=1, ends=1. In general each end <=t has corresponding start <= end <=t, so starts<=t >= ends<=t. With zero-length, equal. So nonnegative.

This algorithm returns best_time None if best remains 0. If there is any positive interval, best >0. Good.

Could there be a positive interval but best not updated because active computed after each start maybe 0 due to ends? Example [0,1) start 0, end 1. At t=0, j ends<=0 none, active=1. update. Good. If start and end same? zero, no.

Now count_active: Use bisect_right both. Could also use start-only? For queries, maybe sort queries and sweep starts/ends to answer all in O(n log n + q log q). Which is faster? Let's examine. 200k queries, bisect 400k C calls. Sorting queries 200k tuples and sweep 200k Python loops. Which is faster? Bisect likely okay. But maybe 2s tight in CPython? Let's estimate more accurately. CPython 3.11? _bisect is C. 400k bisect calls, each ~18 iterations. Each iteration does list access and compare. 7.2M operations in C but with Python object comparisons. Could be ~0.3-0.5s. Sorting two lists 200k ints ~0.05 each. List comp ~0.01. Total <1s. Good.

But if Python 3.10, _bisect C still. Fine.

Could use `bisect_right` from `_bisect` directly? `from bisect import bisect_right` gets C if available. Good.

Potential micro-optimization: If queries length large, list comprehension with two function calls. Could use local `br = bisect_right`, `st = starts`, `en = ends`. Good.
```
def count_active(bookings, queries):
    if not bookings:
        return [0] * len(queries)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    br = bisect_right
    st = starts
    en = ends
    return [br(st, q) - br(en, q) for q in queries]
```
If queries empty, returns [] (list comp). If bookings empty, [0]*len(queries) faster.

Could filter zero-length for count_active? If all zero-length, result zeros. We could detect while building? Not needed. But if many zero-length, bisect still correct. Sorting includes them. Fine.

Potential issue: `bookings` may be a tuple or iterator? Type says list. We assume list. If it's an iterator, list comp consumes. But type list.

Need include `from bisect import bisect_right` at top.

Let's think about memory and time for max_overlap start-only. It builds starts and ends lists. If bookings is large, list comp `[b[0] for b in bookings]` and `[b[1] for b in bookings]` iterates twice. Could build both in one pass to reduce iteration? For 200k, not critical. But maybe under 2s, one pass could help. However list comprehensions are faster than Python for loop with two appends. Two list comps likely faster than one Python loop. Let's keep list comps.

Could use `starts = [s for s, e in bookings]` and `ends = [e for s, e in bookings]`. This unpacks tuple. `b[0]` maybe faster? Unpacking maybe similar. Use `b[0]` to avoid creating? Both. List comp with `b[0]` does BINARY_SUBSCR. Unpacking does UNPACK_SEQUENCE. Which faster? Probably `b[0]` maybe slightly. But readability. Use `b[0]`.

For max_overlap, if bookings empty, list comps produce empty, sort, while false, return (0,None). Could add if not bookings to avoid list comps? If empty, trivial. But `if not bookings` works for list. Add.

For count_active, if bookings empty, return zeros. If queries empty, could return [] before building starts? If queries empty, no need sort. Add:
```
if not queries:
    return []
if not bookings:
    return [0] * len(queries)
```
This saves. But if queries empty and bookings large, avoid work. Good.

For max_overlap, if not bookings return (0,None). Good.

Now, let's consider if max_overlap can be computed using count_active? No.

Potential hidden tests: large negative times, duplicates, zero-length, empty. Need pass.

Let's manually test count_active:
bookings = [(0,5),(2,3),(2,2)] queries [0,1,2,3,4,5]
starts [0,2,2], ends [5,3,2] sorted starts [0,2,2], ends [2,3,5]
q0: br starts 1, br ends 0 =>1 (0,5)
q1:1-0=1
q2: br starts 3, br ends 1 (end 2) =>2: (0,5),(2,3) active, zero not. Good.
q3: br starts3, br ends2 (2,3) =>1: (0,5)
q4:3-2=1
q5:3-3=0. Good.

max_overlap same bookings: starts [0,2,2], ends [2,3,5]
i0 t0 j0 i1 active1 best1 e0
i1 t2 while ends<=2 j1 i2 active1
i2 t2 j1 i3 active2 best2 e2. Actual max 2 at t=2. Good.

Bookings [(0,1),(1,2),(2,3)] max 1 earliest 0. Algorithm: t0 active1 best; t1 j1 i2 active1; t2 j2 i3 active1. Good.

Bookings [(0,10),(1,2),(2,3)] max 2 earliest 1. Algorithm: t0 active1; t1 j0? ends [2,3,10], ends<=1 none, i2 active2 best1; t2 while ends<=2 j1, i3 active2 not >. Good.

Bookings [(0,1),(0,1),(1,2)] max2 earliest0. starts [0,0,1], ends [1,1,2]. i0 t0 i1 active1 best; i1 t0 i2 active2 best e0; i2 t1 j2? ends<=1 j=2, i3 active1. Good.

Now, one subtlety: max_overlap asks "maximum number of bookings covering a single time, and the earliest time at which that maximum is reached. If no booking covers any time, return (0, None)." If there are zero-length bookings only, no booking covers any time. Our best=0, best_time None. Good.

What if there is a booking with start=end but also positive? best positive. Good.

Now, consider if times are integers but "single time" could be any integer, not necessarily event start. We covered.

Now, code style: Need one Python code block containing complete file, nothing else. So final:
```python
from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    if not queries:
        return []
    if not bookings:
        return [0] * len(queries)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    br = bisect_right
    st = starts
    en = ends
    return [br(st, q) - br(en, q) for q in queries]

def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    if not bookings:
        return (0, None)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    n = len(starts)
    i = 0
    j = 0
    best = 0
    best_time = None
    s = starts
    e = ends
    while i < n:
        t = s[i]
        while j < n and e[j] <= t:
            j += 1
        i += 1
        active = i - j
        if active > best:
            best = active
            best_time = t
    return (best, best_time)
```

Need ensure type hint `tuple[int, int | None]` is valid in Python 3.10. Yes. If environment Python 3.9, `int | None` fails. Prompt uses it, so okay. Could avoid type hints to be safe? They asked implement with signatures. Use as given.

Potential performance issue in max_overlap: The inner while `while j < n and e[j] <= t:` for each start. If starts are many and ends are many, total j increments n. But the condition `j < n and e[j] <= t` is checked n + (number of starts) times? Actually for each start, at least one check. 200k checks. Fine.

Could there be a case where `j` lags behind and `active = i - j` negative? No.

Let's think if start-only algorithm fails when maximum is reached at a time that is an end time due to zero-length? No, zero-length doesn't cover. Maximum positive cannot be reached by removing ends. It can only be maintained. Earliest earlier.

Let's formalize proof for ourselves: active(t) = S(t)-E(t). S nondecreasing step at starts, E nondecreasing step at ends. active can increase only when S increases (start) and E does not increase more at same time? At a time with both starts and ends, net change = starts_at_t - ends_at_t. It could be negative, zero, or positive. If positive, there are starts at t. If net positive, max may increase at t. If net zero or negative, no new max. Thus any new max occurs at a time with starts. Our per-start loop computes active after all starts up to current start and ends <= current start. But if at time t there are multiple starts, active after k-th start is not final until last. We update after each; final after last. If net positive, final > previous best, update at last start. Good. If net positive but some ends at t, active after first start might be <= best, after last > best. Update at last. Good.

Could there be a time t with starts and ends where net positive, but active after last start > best, yet earliest time where that max is reached is actually t (same). Good.

Now, consider if there are starts at time t, but some of those starts are zero-length (end=t). They don't cover t. Our active = #starts <=t - #ends <=t includes zero-length starts and ends, cancel. In per-start loop, for a zero-length start at t, if processed before positive start at same t, active may be lower; after positive start, active correct. If all starts at t are zero-length, active unchanged. Good. But order of starts at same time in list is arbitrary (all same). We process them in sorted order (same). j advanced to ends <=t before first start at t, including zero-length ends. So active after each start = previous_active + k - ends_at_t. If some starts zero-length, their ends already subtracted. Wait, zero-length start at t has end=t, so j includes its end. For k-th start at t, active = previous_active + k - ends_at_t. If there are z zero-length starts and p positive starts at t, total starts_at_t = z+p, ends_at_t includes z zero-length ends plus positive ends at t. Actual active at t = previous_active + p - positive_ends_at_t. Our final after all starts = previous_active + z+p - (z+positive_ends) = previous_active + p - positive_ends. Correct. Intermediate after processing some zero-length starts may be lower, but final correct. If max reached at t, final > best, update at last start (which could be zero-length? If final > best, there must be positive net, so at least one positive start; the last start in group might be zero-length or positive, but time same). Good.

Now, could `best_time` be set to a time t where active > best but active final at t is positive, but the particular start iteration that caused update is a zero-length start? If final active > best, after all starts. The update occurs when active crosses best. It could cross on a zero-length start? Zero-length start increases i but its end already subtracted, so active increases by 1 in our formula? Wait, if end already subtracted, processing a zero-length start increases active by 1 in `i - j`, but actual active should not increase due to zero-length. But j includes its end, so previous_active before group already subtracted all ends at t, including zero-length. Then processing any start at t, zero or positive, increases i by 1. But actual active at t should increase only for positive starts, not zero-length. However total final active is correct because number of zero-length starts equals number of zero-length ends subtracted. But intermediate active after processing a zero-length start is artificially higher than actual? Let's examine.

This is subtle! Our per-start algorithm with j advanced to ends <= t before processing starts at t subtracts all ends at t, including zero-length ends. Then it processes starts at t one by one, including zero-length starts. For a zero-length start, its end has already been subtracted, so adding it increases active, but actual zero-length booking does not cover t. However if we process all starts at t, the total addition equals total starts at t, including zero-length, and total subtraction includes zero-length ends, so final active correct. But intermediate active after some zero-length starts may be higher than actual active at t after that many bookings? But we only care about maximum over all times, not intermediate within same time. Could intermediate active exceed actual maximum and cause false best? Example: one zero-length at t and one positive ending at t? Let's construct where final active not max but intermediate due to zero-length start addition before positive end? But ends at t are all subtracted before starts, so positive ends at t are also subtracted. Actual active at t excludes positive intervals ending at t. Our final active excludes them. Intermediate after some starts at t: active = previous_active - ends_at_t + k. Actual active at t after all starts = previous_active - ends_at_t + starts_at_t. Since k <= starts_at_t, intermediate <= final. So if final not > best, intermediate not > best. If final > best, actual max at t is final, so okay. But what about zero-length starts causing intermediate > final? No, k increases, final max at k=starts_at_t. So intermediate not exceed final. Good.

But consider zero-length start's end subtracted, positive start's end >t not subtracted. All starts at t added. Final correct. Intermediate <= final. So no false max above actual at t.

However, what about a zero-length start at t and a positive interval ending at t. previous_active includes positive interval (active before t). ends_at_t includes positive end and zero-length end. final = previous -2 +2 = previous. actual at t: positive ending not active, zero not active => previous-1? Wait previous_active before t includes positive interval ending at t and maybe others. Let's concrete: bookings: A=[0,1), B=[1,1] zero. At t=1, previous_active before t =1 (A). ends_at_t: A end 1, B end 1 =>2. starts_at_t: B start 1 =>1. final =1 -2 +1 =0. actual at t=1: A not active, B zero not active =>0. Good. Intermediate after B start: 1-2+1=0. No false.

Another: A=[0,1), B=[1,1], C=[1,2]. previous=1. ends_at_t: A,B =>2. starts: B,C =>2. final=1. actual: C active =>1. Intermediate after B:0, after C:1. Good.

So per-start algorithm okay.

But wait, if we process starts at t in arbitrary order, and some starts at t are zero-length, some positive, intermediate after positive before zero could be final? Since all same t, order doesn't matter for final. Intermediate values range from previous - ends + 1 to previous - ends + starts. The maximum intermediate is final. So no false above final. Good.

Now, could maximum actual be reached at a time t where there are no starts, but active is higher than at all start times due to ends? Active decreases at ends, so no.

Thus max_overlap algorithm correct.

Let's think about if `bookings` contains tuples with start > end? Prompt says assume start <= end. Good.

Now, potential issue with using `list[tuple[int, int]]` in type hints if `from __future__` not imported and Python <3.9. But prompt likely 3.10. Fine.

Could include `__all__`? Not necessary.

Now, let's consider alternative count_active using sweep sorted queries might be more robust for 2s? Let's analyze possible worst-case where bisect is slower due to Python int comparisons with large ints? Int comparisons of 64-bit are fast. 7.2M comparisons okay.

But 200k queries list comprehension creates result list of 200k ints. Fine.

Could use `array` or `numpy` no.

Potential hidden requirement: "Standard library only." We use bisect.

Now, let's think about CPython version and `bisect_right` with list of ints. In Python 3.11, `bisect` module has C implementation. In some environments, pure Python? The `bisect` module imports `_bisect` and overrides. Standard CPython has C. If pure Python, 400k*18 Python loop ~7.2M Python iterations, maybe ~0.5-1s, still maybe okay? Plus other. Could be close but likely under 2s. If want guarantee, maybe use sweep with sorted queries to avoid bisect pure Python? But sorting queries and sweep also Python loops. Let's compare pure Python bisect: 7.2M loop iterations in Python, each simple, maybe 0.4s? Actually 10M Python loop ~0.5s-1s. Could be okay. But if both functions? separate.

Could implement count_active via sorting queries and two pointers, which is O(n log n + q log q) but Python loops over q and events. Sorting queries tuples maybe heavy. Let's design sweep for count_active:
- Sort starts, ends.
- Sort queries with indices: `order = sorted(range(len(queries)), key=queries.__getitem__)` or `sorted(enumerate(queries), key=lambda x: x[1])`. Sorting 200k tuples maybe ~0.1-0.2s.
- Sweep: i=j=0; for idx in order: t=queries[idx]; while i<n and starts[i] <= t: i+=1; while j<n and ends[j] <= t: j+=1; res[idx]=i-j.
This uses Python while total n+n over all queries, plus q outer. 200k outer + 400k inner = 600k Python iterations, maybe faster than 400k bisect calls? But sorting queries extra. If bisect C, bisect faster. If bisect pure, sweep might be faster. But standard CPython has C. Use bisect.

Could use `bisect_right` on `array`? no.

Now, let's consider if count_active can be optimized by using `bisect_right` with `lo`/`hi`? no.

Potential issue: For count_active, if queries are not sorted, bisect independent. Good.

Now, let's think about memory of result list: 200k ints, okay.

Now, final answer should be only code block. Need no explanations. Ensure code is complete file. Could include docstrings? Not necessary. But code block only.

Let's maybe add small optimizations:
- Use `__slots__`? no.
- Use `sys`? no.

Potential problem: Type hint `list[tuple[int, int]]` will evaluate `list` and `tuple` at function definition. Fine. `int | None` uses `int.__or__`, Python 3.10. If environment 3.9, TypeError. Could use `from __future__ import annotations` to make annotations strings and support 3.9? But `int | None` in annotation with future import is okay in 3.9? PEP 604 syntax is still a syntax error in 3.9? Actually `int | None` is valid syntax in 3.9? The `|` operator between types is evaluated at runtime unless future annotations. In 3.9, `int | None` raises TypeError because int doesn't support |. With `from __future__ import annotations`, annotations are not evaluated, so syntax is okay? The syntax `int | None` is valid in 3.9 (binary or expression), so future import would make it okay. But prompt likely 3.10. To be safe, we could omit type hints or use `Optional[int]`. But user specified signatures with `int | None`. We can include `from __future__ import annotations` to be safe on 3.9, but then `list[tuple[int,int]]` also okay in 3.9? `list[...]` supported 3.9. Future import not harmful. But if Python 3.8, `list[...]` fails at runtime unless future annotations? With future import, annotations are strings, so `list[tuple[int,int]]` not evaluated, syntax okay? `list[tuple[int,int]]` is valid syntax in 3.8? Subscripting list is syntax okay, but at runtime would fail if evaluated; future prevents. So could add `from __future__ import annotations` for compatibility. But standard library only, fine. However some judges use Python 3.10+. Adding future import okay. But if they expect exact signatures? Annotations still present. Good.

But `from __future__ import annotations` must be first statement after docstring. We can include. It may slightly affect performance? No.

Do we need to avoid `int | None` because of Python 3.9? Could use `Optional[int]` from typing. But prompt uses `int | None`. I'd keep and maybe add future import for safety. But if environment is Python 3.10, no issue. If environment is Python 3.8, future import makes annotations not evaluated, but `list[tuple[int, int]]` syntax is okay? Yes, `list[tuple[int, int]]` is a subscription expression, syntactically valid in 3.8. It would be evaluated at function definition without future, causing TypeError? Actually `list` is not subscriptable in 3.8, so TypeError. With future, not evaluated. So future import improves compatibility. But type hints not required. Could include.

However, some online judges use Python 3.11 and disallow `from __future__`? No.

Now, let's think about if `bookings` is a list of lists not tuples? Type says tuple, but `b[0]` works. Good.

Potential issue: `if not bookings` for a list of bookings works. If bookings is a generator, `not bookings` false? Generator truthy, then list comp consumes. But type list. Fine.

Now, let's consider if max_overlap can be further optimized by using `starts.sort(); ends.sort();` and then `for i, t in enumerate(starts, 1):` with while. `enumerate` might be faster than while i<n? Let's see:
```
for i, t in enumerate(starts, 1):
    while j < n and ends[j] <= t:
        j += 1
    active = i - j
    if active > best: ...
```
This avoids manual i increment and index lookup? `enumerate` yields i and t. It still iterates list. Might be faster. Need local `e = ends`, `n = len(e)`. Use `for i, t in enumerate(s, 1):`. This is clean. Let's test correctness: i is 1-based count of starts processed. Good.
```
def max_overlap(bookings):
    if not bookings: return (0,None)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort(); ends.sort()
    n = len(starts)
    j = 0
    best = 0
    best_time = None
    e = ends
    for i, t in enumerate(starts, 1):
        while j < n and e[j] <= t:
            j += 1
        active = i - j
        if active > best:
            best = active
            best_time = t
    return (best, best_time)
```
This is simpler and likely faster than while i<n. `enumerate` in C? It's Python iterator but optimized. It avoids `t = s[i]` and `i += 1`. Good. Use this.

But note: `enumerate(starts, 1)` iterates over all starts, including duplicates. Good.

Could bind `e_j = e[j]`? no.

Potential micro-optimization: Since `j` only increases, and `t` nondecreasing, the while loop total n. Good.

Could use `bisect_right` to advance j in C for each start? That would be O(n log n) but C. Maybe not. Pointer while is fine.

Now, count_active could also use `bisect_right` both. Good.

Let's consider if max_overlap with `for i, t in enumerate(starts, 1)` and `while j < n and e[j] <= t` handles ends at same time as start correctly. Yes, j advanced before active. For zero-length, end subtracted. Good.

Let's test with all zero-length at same time: starts [0,0], ends [0,0]. i=1 t0, while j<2 and e[0]<=0 j=1; e[1]<=0 j=2; active=1-2=-1? Wait! This is a problem! I earlier thought active nonnegative, but with per-start and j advanced to all ends <=t before processing starts, for zero-length starts, j can exceed i, making active negative. Let's recalc: starts [0,0], ends [0,0]. i=1, j becomes 2, active = -1. i=2, active=0. best remains 0. Final active correct, but intermediate negative. That's okay for best? It doesn't update best. But could negative intermediate affect later? j remains 2, i=2 active 0. Good. But active can be negative during processing starts at same time if zero-length ends are subtracted before starts. Does this cause false best? No, best only increases. But could it cause missing a positive max? Suppose at time t, there are zero-length starts and positive starts, and ends at t. j advanced to all ends <=t, including zero-length and positive ends. i processes starts one by one. Active may be negative or low, then increases with each start. Final active correct. If final active > best, update at some start. Good. Negative intermediate not issue.

But is active = i - j with j advanced to all ends <=t valid for intermediate? It may be negative, but final after all starts at t is #starts<=t - #ends<=t, nonnegative. Since we only update best when active > best (best >=0), negative won't update. Good.

However, consider a time t with zero-length starts and no positive starts, but previous active positive. Example A=[0,1), B=[1,1] zero. starts [0,1], ends [1,1]. i=1 t0: j=0 active=1 best=1 e0. i=2 t1: while ends<=1 j=2; active=0. best remains 1. Good. No false.

What if previous active 0, zero-length starts at t, j advanced to 2, i=1 active=-1, i=2 active=0. best 0. Good.

But could active negative cause `active > best` false, okay. But is it possible that final active at t is positive but intermediate after some starts is still negative, then later positive; update at positive. Good.

Now, but there is a more subtle issue: Because j is advanced to all ends <= t before processing any starts at t, for duplicate starts at t, active after k-th start = k - ends_at_t + previous_starts_less - previous_ends_less. The final after all starts at t is correct. The maximum intermediate is final (since k increases). So if final > best, update at final (last start). Good. If final <= best, no false. Negative intermediate doesn't matter.

Thus algorithm still correct, though active can be negative intermediate. But best_time? If best positive reached at t, update at last start. Good.

Could there be a case where final active at t is positive and > best, but the last start at t is zero-length, and update occurs at zero-length start. best_time t, actual max at t positive due to other positive starts. Fine.

Now, consider if all starts at t are zero-length and previous active positive, final active = previous - positive_ends? Could be lower. No update.

So max_overlap with enumerate works.

But wait, if active can be negative, and best initial 0, no update. If all zero-length, best_time None. Good.

Now, is it possible that maximum positive is reached at a time t, but due to zero-length starts, the final active after all starts at t is positive, but the update occurs after processing a zero-length start that is last in the list. Since all starts at t have same t, best_time t. Good.

Now, let's think about if `j` advanced to all ends <= t can make active negative for a start at t that is positive but there are many zero-length ends at t. Example 100 zero-length at t, 1 positive start at t, previous active 0. ends_at_t=100, starts_at_t=101. final active=1. Intermediate: i=1 active=-99, ..., i=101 active=1. Update at last start. Good. If the positive start is not last in the list (order among equal starts arbitrary), active may reach 1 before last? Suppose positive start processed 50th, active=-49? Wait ends=100, i=50 active=-50; after all 101 active=1. It reaches 1 only at i=101, which is last start (could be zero-length). But actual max 1 at t. Update at last start, time t. Good. If positive start processed last, update at positive. Either way time t.

Now, could active exceed final intermediate? No, i increases, j fixed, so active increases monotonically within group. Final max. Good.

Thus correct.

But one concern: The maximum active at time t should be computed after processing all starts at t and all ends at t. Our final after last start at t does that. But if there are starts at t and ends at t, and there are also starts at later times, j will not advance until later t. Good.

Now, let's consider if using `while j < n and e[j] <= t` for each start can be optimized by grouping starts to avoid repeated while condition and negative active weirdness. But fine.

Potential issue with negative active and best: Suppose best=0, active negative, then later in same group active positive but not > best? If positive 0? no. If positive 1, update. Good.

Now, let's think about if max_overlap should ignore zero-length bookings entirely. Our algorithm effectively does, but intermediate negative may be weird. Could filter zero-length to avoid negative and maybe speed. But no need.

However, filtering zero-length could simplify and avoid negative active, and if all zero-length return early. But building filtered lists maybe overhead. Let's evaluate if no filter could cause a false max due to intermediate active > final? We established active monotonic within group, final max. But what about across groups? j advanced to ends <= current t. For next group t2 > t, j may advance further, active = i2 - j2. This is actual active at t2 after all starts <=t2 and ends <=t2. Good. The maximum over groups final values. We update possibly at intermediate values within group, but those are <= final value of same group. So if an intermediate value > best, final value >= intermediate > best, so actual max at that time is at least that. Thus no false positive. Good.

Now, let's consider if active final at a start time t could be less than an intermediate value at an earlier start time t' due to j not advanced? No, intermediate <= final at t'. So best only actual.

Thus max_overlap correct.

Let's maybe add a comment? Final code can have comments, but not necessary. The user asked code block only. Comments okay. But maybe keep concise.

Now, let's think about possible alternative for count_active using `bisect_right` both. Need ensure import. Good.

Potential issue: If `queries` contains non-int? Type int. Fine.

Now, let's consider if there is a requirement that each function must finish under 2 seconds for largest inputs in CPython. Our code likely passes. But let's further optimize count_active for worst-case 200k queries. List comprehension with two `br` calls. Could we reduce function calls by using `bisect_right` on a combined list? No.

Could use `array` and `bisect`? no.

Could use `sorted` and `itertools`? no.

Maybe use `bisect_right` from `_bisect` directly to avoid module lookup? `from bisect import bisect_right` already.

Could use `br = bisect_right` and `st = starts; en = ends`. Good.

Could use `res = [0] * len(queries); for idx, q in enumerate(queries): res[idx] = br(st,q)-br(en,q)`. List comprehension faster.

Could use `map` with a custom function? Slower.

Now, let's think about if `bookings` is very large and `queries` small. We still sort bookings. Necessary. If queries empty, we return early. Good.

If bookings empty and queries large, return zeros. Good.

For max_overlap, if bookings empty return. If bookings non-empty but all zero-length, we sort and loop. Could filter zero-length to return early. But worst-case all zero-length 200k, sorting two lists and loop 200k. Under 2s. But if we want optimize, we could filter zero-length in max_overlap using list comprehensions with `if s < e`. This would make all zero-length O(n) no sort. But non-zero worst-case double condition. Which is better for 2s? Let's benchmark mentally: 200k list comp with condition maybe 0.02s each, two =0.04. Sorting 200k ints 0.05 each. If all zero-length, filtering saves sort 0.1. If non-zero, adds condition overhead maybe 0.02. Not big. Could filter to avoid negative active and maybe speed all-zero. But if we filter, starts and ends lengths equal (positive intervals). Then active = i - j nonnegative. Code:
```
starts = [b[0] for b in bookings if b[0] < b[1]]
ends = [b[1] for b in bookings if b[0] < b[1]]
if not starts: return (0, None)
```
This iterates bookings twice with condition. Could be okay. But if all non-zero, condition always true, overhead small. It also reduces n if zero-length. I lean to filter for max_overlap because zero-length bookings cover nothing and can cause negative intermediate; filtering makes semantics clearer. But performance? Two list comps with condition vs two without. The condition `b[0] < b[1]` requires two BINARY_SUBSCR and compare. Without condition just one BINARY_SUBSCR. For 200k, overhead maybe 0.01-0.02s. Acceptable. It may save sorting if many zero-length. Under 2s, either fine.

For count_active, filtering zero-length could reduce sort and bisect sizes, but condition overhead and two passes. If all non-zero, slower. If many zero-length, faster. Worst-case likely non-zero, so no filter. But zero-length all count_active: sorting 200k and 400k bisects? Actually queries 200k, bisect on 200k zero-length lists. Still okay. Filtering would return zeros after O(n) maybe faster. But not necessary.

Could we detect zero-length only? Not worth.

Now, let's think about if max_overlap with no filter and negative intermediate could affect `best` if best is negative? best initial 0, so no. Good.

Now, let's consider if there is any issue with using `None` in type hint `int | None` and returning `(0, None)`. Good.

Now, let's maybe write final code with future import? If we include `from __future__ import annotations`, then type hints not evaluated. But `from bisect import bisect_right` after future. Code:
```
from __future__ import annotations
from bisect import bisect_right

def count_active(...):
...
```
Is `from __future__ import annotations` allowed in a module saved as solution.py? Yes. It must be at top. It may be unnecessary. Could it cause issues in some judge? No.

But if they use Python 3.10, no difference. If they use Python 3.8, it helps. However, `list[tuple[int, int]]` with future import is okay, but the function signature in runtime will have string annotations. Fine.

One potential downside: Some type checkers? no.

Now, let's think about if the prompt says "Reply with one Python code block containing the complete file, nothing else." If we include future import, still complete file. Good.

Now, let's consider if we should include `if __name__ == '__main__':`? No.

Now, let's do more rigorous correctness proof for max_overlap with per-start and j advanced to ends <= t. We don't need in final, but ensure no hidden bug.

Define sorted starts S[1..n], ends E[1..n]. For each i from 1 to n, t=S[i]. Let j_i = max {j | E[j] <= t}. Our loop maintains j = j_i (nondecreasing). active_i = i - j_i. This equals number of intervals with start <= t minus number with end <= t. Since each interval has start <= end, this is nonnegative for final i? Wait for i not necessarily all starts <=t? i is count of starts up to current index, which includes all starts with time <= t? Since S sorted, if there are duplicate starts at t, for i before the last duplicate, i is not all starts <=t. active_i may not equal actual active at t. But for the last duplicate at t, i = count starts <=t, active = actual. For i before last, active_i <= actual at t (because i smaller, j same). It could be negative. We update best on any active_i > best. If active_i > best, then actual at t >= active_i > best, so best is valid (there exists time t with at least that many active). Earliest time? Suppose active_i > best at i not last duplicate, best_time=t. Actual max at t maybe higher, but time t same. If best was lower, earliest time for at least active_i is t? Could it be earlier? best lower before, so no. Good. If actual max at t is higher and reached only at last duplicate, we update at last duplicate (or earlier if crossed). Time t. Good.

What if active_i > best for i before last duplicate, but actual active at t is higher; best_time t. Good.

Could active_i > best at a time t where actual active at t is lower? Since actual at t = count starts <=t - count ends <=t. For i before last duplicate, count starts processed i < count starts <=t, so actual = active_i + (remaining starts at t) >= active_i. So actual not lower. Good.

Thus any update corresponds to actual active at same time >= updated value. And if actual maximum M>0, at the last start time t* where M first reached, active at last duplicate = M > previous best, so update occurs no later at t*. Thus best found. Earliest: We process starts in nondecreasing time. The first time any active_i > best (which tracks max found so far) occurs at the earliest time where actual active exceeds all previous actual maxima. Need ensure if actual active at time t is M but active_i crosses M only at last duplicate, and there was an earlier time t' < t with actual active M? Then best would already be M, no update. If not, t is earliest. Good.

Now, count_active correctness: For query q, active = |{b: s<=q}| - |{b: e<=q}| because for each booking, if s<=q and e>q active; if e<=q inactive; since s<=e, any inactive with s<=q has e<=q; any active has s<=q and e>q. The set of bookings with s<=q minus those with e<=q gives active. Zero-length: s=e<=q, included in both, cancel. `bisect_right` counts <=. Good.

Now, let's think about if times can be -10^9 to 10^9, int. Sorting okay.

Potential issue: If `bookings` is a list of tuples, `b[0]` and `b[1]` are Python ints. If they are `numpy.int64`? Standard library only, no.

Now, let's consider if we can combine starts/ends building for count_active and max_overlap to avoid double iteration? They are separate functions, no shared.

Now, let's think about if the judge measures time including import. Import bisect negligible.

Now, let's maybe run through a random small test mentally comparing to brute force.
Bookings: [(5,5), (5,6), (6,7), (4,6)]
Queries: 4,5,6,7
starts [5,5,6,4] sorted [4,5,5,6]; ends [5,6,7,6] sorted [5,6,6,7]
q4: br starts <=4 =1, ends<=4=0 =>1 ([4,6])
q5: starts<=5=3, ends<=5=1 =>2 ([4,6],[5,6]) zero not
q6: starts<=6=4, ends<=6=3 =>1 ([6,7])? [4,6] ends at6 inactive, [5,6] inactive, [6,7] active. yes.
q7: starts<=7=4, ends<=7=4 =>0.
max_overlap brute: t4 active1, t5 active2, t6 active1, max2 earliest5.
Algorithm max: starts [4,5,5,6], ends [5,6,6,7]
i1 t4 j0 active1 best1 e4
i2 t5 while ends<=5 j1 active1
i3 t5 j1 active2 best2 e5
i4 t6 while ends<=6 j3 active1. Good.

Now, consider negative:
bookings [(-5,-3), (-4,-2)] max2 earliest -4. starts [-5,-4], ends [-3,-2]
i1 t-5 j0 active1 best -5
i2 t-4 j0 active2 best -4. Good.
count q -4: br starts 2, br ends 0 =>2. q -3: starts2, ends1 =>1. Good.

Now, let's think about if `max_overlap` should return earliest time as int, not None. If best positive, best_time set to some start int. Good.

Now, potential issue with `if not bookings` when bookings is a list of tuples, okay. If bookings is a custom sequence with __len__? okay. If bookings is a generator, `not bookings` false, list comp consumes. But `if not bookings` on generator always false (unless custom), okay. But type list.

Now, let's consider if we should use `sys.stdout`? no.

Now, final code. But before final, let's think if there is any hidden requirement about "half-open integer intervals" and "booking covers time t when start <= t < end". For max_overlap, "maximum number of bookings covering a single time" could be over all integer times, not just event starts. We covered. If times are integers, active count can change at start and end. If there is a gap with no integer times? Example interval [0,1) covers integer 0. If start=0,end=1. If start=0,end=0 covers none. If start=0,end=2 covers 0,1. Max at 0. Good. If start=-1,end=0 covers -1. Max at -1. Good.

What if start and end are not consecutive integers, e.g., [0,2) covers 0,1. Max at 0. Good.

Now, let's consider if there is a possibility that maximum is reached at a time that is not a start because of integer discreteness and end at t+1? Example interval [0,2) active at 0 and 1. Earliest 0 start. Good.

Now, let's think about if count_active queries can be outside range. bisect handles.

Now, performance of max_overlap with `for i, t in enumerate(starts, 1): while j < n and e[j] <= t: j += 1`. If starts and ends are large lists, `e[j] <= t` compares ints. Total 200k comparisons for ends plus 200k for condition false. Good.

Could use `while j < n:` and break? Current fine.

Potential micro-optimization: Since `t` nondecreasing, and `e` sorted, we can use `bisect_right(e, t)` to set j in C, but called n times (200k) -> 3.6M comparisons C, maybe okay but more than pointer. Pointer while total 200k increments, better.

Now, let's consider if `active = i - j` could be computed incrementally to avoid subtraction? We could maintain active = active + 1 - (ends advanced count). But need count ends advanced. Current subtraction simple.

Could optimize inner while by local `e_j = e[j]`? no.

Now, let's think about if list comprehensions for starts/ends in max_overlap could be replaced by `starts = [s for s, _ in bookings]` and `ends = [e for _, e in bookings]`. Which is faster? `b[0]` maybe. Use `b[0]`.

Now, let's consider if we should include type hints for return `list[int]` and `tuple[int, int | None]`. Yes.

Now, final answer code block only. Ensure no trailing explanation.

Double-check import order with future:
```
from __future__ import annotations
from bisect import bisect_right
```
If we include future, `bisect_right` import after is fine. Future import must be at beginning of file, before other code except docstring/comments. Good.

But if the judge uses Python 3.10, future import no issue. If they use Python 3.8, `list[tuple[int, int]]` in annotation with future is okay, but `tuple[int, int | None]`? The annotation is a string, not evaluated. Syntax `int | None` is valid in 3.8? Let's confirm: In Python 3.8, `int | None` is a binary or expression, syntactically valid. It would evaluate to TypeError at runtime, but future prevents evaluation. So okay. `list[tuple[int, int]]` syntactically valid (subscript). Good.

Now, one more subtle performance issue: `from __future__ import annotations` makes all annotations strings, but function signatures still create `__annotations__` dict with strings. Negligible.

Now, let's think about if the problem expects module to be saved as solution.py and functions importable. Our code defines them. Good.

Now, let's consider if there is any issue with using `None` in return type with future import and Python 3.8? no.

Now, let's maybe add docstrings? Not needed, but could. The final answer should be code only. Docstrings okay but extra. Keep minimal.

Now, let's think about if `count_active` with `if not bookings` after `if not queries` is correct. If queries empty, return [] even if bookings invalid? fine. If bookings empty, return zeros. If bookings is a generator, `if not bookings` false, then list comp consumes. But `if not queries` if queries generator? Type list. If queries is generator, `if not queries` false, then `[0] * len(queries)` would fail if bookings empty because generator no len. But type list. Fine.

Could avoid `len(queries)` if queries is iterator? Not required. But to be robust, we could not special-case bookings empty? If queries is list, fine. The prompt says list.

Now, let's consider if `bookings` can be empty list and `queries` large. `[0] * len(queries)` creates list of references to int 0. Good.

Now, let's think about if `max_overlap` with no filter and all zero-length can produce `best_time` None. Yes. But active negative intermediate, best 0. Good.

Let's test all zero-length with different times:
bookings [(0,0),(1,1)] starts [0,1], ends [0,1]
i1 t0 j->1 active0
i2 t1 j->2 active0. best None. Good.

Now, consider zero-length and positive where positive max occurs at same time as zero-length ends causing negative intermediate:
bookings: 100 zero at 0, one [0,1]. starts 101 zeros? Actually 100 zero + positive start 0, ends 100 zero + 1. starts [0]*101, ends [0]*100 + [1]. i from1 to101, j after first t0 becomes100. active i-100. For i=100 active0, i=101 active1 best1 e0. Good. Actual max1 at 0. Good.

Now, consider positive interval ending at 0 and zero-length at 0, previous active? start<=end, positive ending at 0 must start <=0. Example [ -1,0), zero [0,0]. starts [-1,0], ends [0,0]. i1 t-1 j0 active1 best -1. i2 t0 j->2 active0. best -1. Actual max1 at -1. Good.

Now, consider [ -1,0), [0,1], zero [0,0]. starts [-1,0,0], ends [0,0,1]. i1 t-1 active1 best -1. i2 t0 j->2 active0. i3 t0 j2 active1 not >. Actual at 0: [0,1] active, zero not, [-1,0) not =>1. Max1 earliest -1. Good.

Now, consider [0,1], [1,2], zero [1,1]. starts [0,1,1], ends [1,1,2]. i1 t0 active1 best0. i2 t1 j->2 active0. i3 t1 active1 not >. Actual max1 earliest0. Good.

Now, let's think about if max can be 0 but best_time set? No, condition active > best, best=0. active could be positive? then best positive. If active negative, no. If active 0, no. Good.

Now, let's consider if there is a booking with start=end and start negative, no issue.

Now, potential issue: In max_overlap, if `bookings` is non-empty but all zero-length, `starts` and `ends` non-empty, sort, loop. Could return (0,None). Good.

Now, let's think about if the judge checks `max_overlap([]) == (0, None)`. Our `if not bookings` returns. Good.

Now, let's consider if the judge checks `count_active([], [1,2]) == [0,0]`. Our if not queries false, if not bookings true, return [0,0]. Good.

Now, let's think about if the judge checks `count_active([(0,0)], [0]) == [0]`. starts [0], ends [0], br both 1 =>0. Good.

Now, let's consider if the judge checks `max_overlap([(0,0)]) == (0, None)`. Good.

Now, let's think about if the judge checks large duplicates. Sorting stable not needed.

Now, let's consider if there is any issue with using `bisect_right` on lists of ints with query int. Good.

Now, let's maybe think about alternative using `bisect_right` for count_active but if `bookings` has zero-length, starts and ends lists include them. For query q, `br(starts,q) - br(ends,q)` can be negative? For valid intervals, #starts<=q >= #ends<=q? With zero-length, equal for those. For any q, each end<=q has start<=end<=q, so starts count >= ends count. So nonnegative. Good.

Now, let's consider if `bookings` could contain start=end and start>end? no.

Now, let's think about if the problem wants "earliest time at which that maximum is reached" maybe if maximum is 0 and no booking covers any time, return None. If maximum 0 but there are zero-length bookings, no booking covers any time, None. Good.

Now, let's consider if maximum positive but earliest time could be a time where no booking starts but active is max due to a booking that started earlier and no ends? Earliest would be that earlier start. Good.

Now, let's think about if active can increase at a time with both starts and ends, but net positive. Our algorithm updates at that time. Good.

Now, let's consider if active can increase at a time with starts and ends but net positive, and the maximum was already reached earlier at same active value? Then no update, earliest earlier. Good.

Now, let's think about if there are multiple bookings with same start and end, max count. Good.

Now, let's consider if the time values are up to 10^9, but negative. Sorting and comparisons fine.

Now, let's think about if the module should not print anything. It doesn't.

Now, final code likely accepted.

But let's revisit count_active: We use `bisect_right` for ends. Some might use `bisect_right(starts, q) - bisect_right(ends, q)`. Correct. Let's double-check with q before start: starts<=q 0, ends<=q maybe 0 because end>=start>q? If start>q, end>=start>q, so ends<=q 0. Good. If q between start and end: starts 1, ends 0. If q after end: starts1, ends1. Good.

Now, let's think about if there are bookings with start=end and q less: both 0; q equal: both 1; q greater: both 1. Good.

Now, potential performance issue: `bisect_right` is a Python function that accepts optional `lo`, `hi`. We call with two args. Good.

Could use `br(st, q, 0, n)`? no, default hi=len. Passing hi maybe slower.

Now, let's think about if list comprehension `[br(st, q) - br(en, q) for q in queries]` captures `br`, `st`, `en` from local scope. In Python 3, list comp has its own scope, but local variables are cell? Actually free variables? It may be slightly slower due to closure? In CPython, list comp accesses outer locals via closure, which is a bit slower than local? If we define a helper? No. We can use a for loop with local variables? List comp is still optimized but closure access maybe. Alternative:
```
res = [0] * len(queries)
for idx, q in enumerate(queries):
    res[idx] = br(st, q) - br(en, q)
return res
```
This uses local variables in function scope, no closure? The for loop is in function scope, accesses locals directly. List comp in Python 3 creates a function, so `br`, `st`, `en` are free variables, accessed via LOAD_DEREF, slightly slower. But list comp loop overhead is lower. Which is faster? Usually list comprehension is faster even with closure. But we can avoid closure by using `map`? no.

Could use `return [bisect_right(starts, q) - bisect_right(ends, q) for q in queries]` with globals? slower.

We can bind `br` and use list comp. Fine.

If we want to avoid closure, we could use a local function? no.

Could use `res = [0] * len(queries); for i, q in enumerate(queries): ...` might be comparable. List comp generally faster. Keep.

Now, max_overlap `for i, t in enumerate(starts, 1):` uses local variables. Good.

Potential micro-optimization in max_overlap: Use `e = ends; n = len(e); j = 0; best = 0; best_time = None; for i, t in enumerate(starts, 1): while j < n and e[j] <= t: j += 1; active = i - j; if active > best: ...`. Good.

Could use `while j < n:` with `if e[j] > t: break` to avoid double condition? Current `while j < n and e[j] <= t` does two checks. Alternative:
```
while j < n:
    if e[j] > t: break
    j += 1
```
This may be faster if many ends advanced? It does one check for j and one for e. Current does j check and e check. Similar. Current short-circuits. Keep.

Could use `for` loop over ends? no.

Now, let's think about if `j` can be advanced beyond `i` causing active negative. We accept. But if active negative and best 0, no update. If later active positive, update. Good.

Now, let's consider if filtering zero-length in max_overlap would avoid negative and maybe make active monotonic nonnegative. But no need.

However, one subtle bug could arise from updating best on intermediate active values that are less than final but greater than best, and then final active at that same time is even greater. That's fine. But what if intermediate active value is greater than best, but final active at that time is actually lower because j will advance later within the same time? Wait, j is advanced to all ends <= t before processing starts at t. It will not advance further for the same t. For duplicate starts at t, j fixed. So final >= intermediate. Good.

What if there are ends at t that are not advanced because `e[j] <= t` but j already beyond? no.

Now, let's think about if starts list has times nondecreasing. Yes sorted.

Now, let's consider if `max_overlap` could be computed by `best = max(i - j for i,t in enumerate(starts,1) ...)` but need earliest. Our loop fine.

Now, let's think about if there is any issue with `best_time` remaining None when best positive? No, if best positive, condition active > best set best_time. active int. Good.

Now, let's consider if `active` can be a bool? no.

Now, final code with future import. Let's decide whether to include future import. The prompt likely expects Python 3.10, but future import is safe. However, some automated graders may compare code? no. Include? It adds a line. Fine.

But if the environment uses Python 3.10 and has `from __future__ import annotations`, no issue. If they use PyPy? PyPy supports future. Performance? PyPy may not have C bisect? It has RPython? But prompt says CPython. Good.

Now, let's think about if `bisect_right` in CPython with list of ints uses `PySequence_GetItem`? It uses `PyList_GetItem`? The C implementation uses `PySequence_GetItem`? Actually `_bisect` uses `PySequence_GetItem` maybe, which for list returns borrowed? It may be slightly slower. Still fine.

Now, let's consider if we can use `array('q')` for starts/ends to reduce memory and maybe speed? Sorting array? `array` has no sort? It has `tolist`? Not worth.

Now, let's think about if the input bookings list contains tuples of Python ints, list comp `[b[0] for b in bookings]` creates a list of references to int objects. Sorting list of references. Good.

Now, let's consider if we should delete starts/ends after use? Function returns, memory freed. Good.

Now, let's think about if the judge calls functions multiple times with large inputs. Each call allocates. Fine.

Now, potential issue: In `count_active`, if `bookings` is empty, we return `[0] * len(queries)`. If `queries` is a list of 200k, okay. If `queries` is a tuple, len works. Good.

Now, let's think about if `queries` can be None? Type list. no.

Now, let's consider if we need to handle `start == end` covers nothing in max_overlap. Our algorithm effectively cancels, but intermediate negative. Good.

Now, let's maybe prove with a case where zero-length starts cause active negative and then positive max at same time, but best_time maybe set to a later time incorrectly? Example: previous best 0. At t=0, 100 zero-length, 1 positive [0,1]. active sequence -99..1, update at i=101 best_time 0. Good. If positive start is processed before zero-length starts, active sequence 1,0,-1,...? Wait, order among equal starts is arbitrary but stable from original list. Suppose positive start first, then 100 zero-length. j=100 (zero ends) + maybe positive end? positive end 1 not <=0. active i=1: 1-100=-99? Wait j includes zero ends 100, not positive end. If positive start first, active = 1 - 100 = -99. Then zero starts increase to 1 at last. So update at last zero. Time 0. Good. If there are 100 zero ends and 101 starts, final 1. It reaches 1 only at i=101. Good.

What if there are 100 zero-length and 2 positive starts, final 2. active reaches 1 at i=101, 2 at i=102. Updates at 101 best=1, 102 best=2, time 0. Good.

Now, could active reach a value that is not actual active at any time? It is <= final actual at t, so actual at t is at least that. So valid.

Now, let's think about if max_overlap should consider time `t` where active count is maximum but `t` is not integer? If continuous, active changes at start/end, earliest still start. Good.

Now, let's consider if there is a booking with start=end and no positive, but active intermediate negative? best 0. Good.

Now, let's think about if `max_overlap` with no filter and all zero-length at same time: active negative for first n-1 starts, 0 at last. best 0. Good.

Now, let's consider if `max_overlap` with no filter and zero-length at time t plus previous active positive could cause active negative then back to previous? Example previous active 1, 100 zero at t, no positive. j advances 100, i processes 100 starts. active = i - (previous_ends +100). previous active = previous_starts - previous_ends =1. For i=100, active = previous_starts+100 - previous_ends -100 =1. Wait, if previous active 1, final active 1? But zero-length at t should not affect, actual active at t = previous active? If previous interval ends at t? Let's construct previous active 1 from interval [0,1), zero at 1. previous active before t=1 is 1. ends_at_t includes previous end and zero end =2. starts_at_t zero=1. final active = previous_starts (1) +1 - (previous_ends 0 +2) =0. Actual at t=1: previous interval inactive, zero inactive =>0. Good. active sequence i=1: 1+1 -2 =0. Not negative. If previous active 1 and 100 zero at t, plus previous end? ends_at_t=101, starts=100, final=0. active i=100: previous_starts 1 +100 -101 =0. It stays 0? i=1:1+1-101=-99? Wait previous_starts=1, previous_ends=0, ends_at_t=101 (100 zero + previous end). j total=101. i=1 active=1+1-101=-99. i=100 active=1+100-101=0. So intermediate negative, final 0. best previous 1, no update. Good.

Now, if there is also one positive start at t, final active 1. active reaches 1 at i=101. Good.

Thus no false max.

Now, let's think about if filtering zero-length would make max_overlap simpler and avoid negative. But current okay.

Now, let's consider if count_active could be affected by zero-length in a way that `bisect_right` both cancels. Good.

Now, let's think about if the problem expects `max_overlap` to return earliest time as `int | None`, but if max=0 and there are zero-length bookings, no booking covers any time, None. Good.

Now, let's consider if there is a booking with start=end and start is the earliest time, but max positive later. best_time later. Good.

Now, let's think about if there is a booking with start=end and positive max at same time, best_time that time. Good.

Now, let's consider if the judge uses `from solution import count_active, max_overlap`. Our module name solution.py. Good.

Now, let's think about if we need to avoid using `list[tuple[int, int]]` because of Python version. Future import helps. But if the judge uses Python 3.8 and does not allow `from __future__`? It does. Good.

Now, let's consider if the final answer should not include `from __future__` because they said standard library only, future is standard. Fine.

Now, let's maybe include a docstring at top? Not necessary. If include, code block still okay. But "nothing else" means no explanation outside, but docstring inside okay. Keep minimal.

Now, let's think about if there is any issue with `bisect_right` and `None`? no.

Now, let's consider if we can further optimize count_active by using `bisect_right` on `starts` and `ends` but if queries are many and sorted, maybe sweep faster. But current likely fine. Let's maybe estimate CPython 3.11 on modern CPU: sorting 200k ints ~0.04s, list comp ~0.01, 200k bisect_right calls? Actually 400k calls. Each bisect_right C function call overhead ~0.1 micro? 400k*0.1us=0.04s. Each bisect loop 18 iterations, each iteration maybe 0.05us? 7.2M*0.05us=0.36s. Total ~0.5s. max_overlap: list comps 0.02, sort 0.08, for loop 200k with while total 200k increments. Python for loop 200k ~0.01? Actually 200k iterations with simple operations ~0.02-0.05. while increments 200k ~0.02. Total <0.2. Good.

If CPython 3.8 slower, still under 2.

Now, let's think about if `bisect_right` pure Python fallback would be 400k function calls + 7.2M Python loop. 7.2M Python iterations maybe ~0.4s? Actually Python 10M simple loop ~0.5s in 3.11, maybe 1s in 3.8. Plus function calls. Could be ~1.5s. Still under 2 maybe. But if both functions? separate. Good.

Now, let's consider if max_overlap with no filter and all zero-length: for loop 200k, inner while first iteration advances j to n, then for remaining starts while condition j<n false. So 200k outer, 200k inner increments. Good.

Now, let's think about if `max_overlap` could be optimized by filtering zero-length to return early all-zero. But not necessary. However, if all zero-length, our algorithm does sort two lists of 200k and loop. Filtering would do two list comps with condition and return. Which is faster? Maybe similar. Under 2s.

Now, let's consider if there is a hidden test with 200k bookings all zero-length and 200k queries. count_active no filter sorts and bisects. Could be ~0.5s. max_overlap sorts and loops ~0.2s. Fine.

Now, let's think about if memory limit is low. Starts/ends lists 200k pointers each ~1.6MB, plus bookings list of tuples ~200k*56? ~11MB, ints ~28 bytes each maybe 11MB, total <50MB. Fine.

Now, let's consider if we should use `__slots__`? no.

Now, let's think about if the problem wants "Python module" maybe no top-level code. Good.

Now, final code:
```
from __future__ import annotations
from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    if not queries:
        return []
    if not bookings:
        return [0] * len(queries)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    br = bisect_right
    st = starts
    en = ends
    return [br(st, q) - br(en, q) for q in queries]

def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    if not bookings:
        return (0, None)
    starts = [b[0] for b in bookings]
    ends = [b[1] for b in bookings]
    starts.sort()
    ends.sort()
    n = len(starts)
    j = 0
    best = 0
    best_time = None
    e = ends
    for i, t in enumerate(starts, 1):
        while j < n and e[j] <= t:
            j += 1
        active = i - j
        if active > best:
            best = active
            best_time = t
    return (best, best_time)
```

Let's double-check `max_overlap` with no filter and zero-length all: active can be negative, but `best` remains 0. However, `active` negative and `best` 0, no update. Good.

But wait: If active negative, and later active positive but less than best? best 0, positive >0 update. Good.

Now, consider if active can be negative and then later in same group positive, but `best_time` set to t. Good.

Now, let's think about if `active` can be negative and `best` is 0, but `active > best` false. Good.

Now, one potential issue: The maximum number of bookings covering a single time cannot be negative. Our `best` remains nonnegative. Good.

Now, let's consider if `max_overlap` should return `(0, None)` if no booking covers any time. If there are positive intervals, best positive. If all zero-length, best 0. Good.

Now, let's think about if there is a booking with start=end and start time is the only event, but active final 0. best_time None. Good.

Now, let's consider if there is a booking with start=end and another positive interval that starts and ends at same time? positive cannot start=end. Good.

Now, let's think about if `max_overlap` with no filter can set `best_time` to a time where active intermediate > best but final actual at that time is even higher, so okay. But what if active intermediate > best at time t, but actual active at time t is higher, and the earliest time where actual active reaches that higher value is t, but we set best to lower intermediate and best_time t. Later in same group, active higher > best, update best to higher, best_time t. Final best correct. If no later higher, best lower but actual at t equals lower? If intermediate lower than final? final would be higher and update. If final equals intermediate (last start), actual equals best. Good.

Now, let's consider if active intermediate could be > best but actual at t is higher, and there is an earlier time t' < t where actual active was already higher? Then best would have been higher, contradiction. Good.

Now, let's think about if `max_overlap` could miss a maximum that occurs at a time with no starts but active is higher than all start-time active values due to ends? Active decreases at ends, so no.

Now, let's consider if `max_overlap` could miss a maximum at time -infinity? no.

Now, let's think about if `count_active` could be optimized by using `bisect_right` for starts and `bisect_right` for ends. Good.

Now, let's consider if there is any issue with `bisect_right` on a list of ints and query `q` being a bool? bool is int subclass, fine.

Now, let's think about if the judge uses `typing` check? no.

Now, final answer should be one code block. Ensure no extra text.

Before final, let's maybe consider an alternative max_overlap using events and group that avoids negative intermediate and might be more obviously correct. But start-only is efficient. Could there be a hidden case where start-only with j advanced to ends <= t before starts at t fails because active at t should be computed after removing ends and adding starts, but if there are starts at t that are zero-length, their ends should be removed, but we removed them before adding. Final correct. Good.

Let's test a random small case by brute force mentally with zero-length and positive ending at same time:
Bookings: A=[0,2), B=[1,1], C=[2,3]
Actual: t0: A=1; t1: A=1 (B zero); t2: C=1 (A ends, B zero); max1 earliest0.
starts [0,1,2], ends [2,1,3] sorted ends [1,2,3]
i1 t0 j0 active1 best0
i2 t1 while e[0]=1<=1 j1; active=1 (i2-j1) not >
i3 t2 while e[1]=2<=2 j2; active=1 not >. Good.
Note at t1, j advanced to end of B (zero) but A end 2 not. active=1. Good.

Bookings: A=[0,1), B=[1,1], C=[1,2]
Actual t0 A=1; t1 C=1; max1 earliest0.
starts [0,1,1], ends [1,1,2]
i1 t0 active1 best0
i2 t1 j->2 active0
i3 t1 active1 not >. Good.

Bookings: A=[0,1), B=[1,1], C=[1,2], D=[1,2]
Actual t0 1, t1 2, max2 earliest1.
starts [0,1,1,1], ends [1,1,2,2]
i1 t0 active1 best0
i2 t1 j->2 active0
i3 t1 active1
i4 t1 active2 best1. Good.

Now, consider if order of starts at t1 is C,D,B (positive, positive, zero). j=2. i2 active0, i3 active1, i4 active2. update at i4 (zero) time1. Good.

Now, consider if order is B,C,D. i2 active0, i3 active1, i4 active2. update at i4 positive. Good.

Now, all good.

Let's think about if `max_overlap` could be made more robust by filtering zero-length to avoid negative and maybe make active nonnegative. If we filter, code:
```
starts = [b[0] for b in bookings if b[0] < b[1]]
ends = [b[1] for b in bookings if b[0] < b[1]]
if not starts: return (0, None)
```
Then active = i - j nonnegative. But two list comps with condition. Which code is more likely to be accepted under 2s? Both. Filtering may be slightly slower in worst-case non-zero but still fine. It also reduces n if zero-length. I might choose filtering for semantic clarity and avoid negative intermediate. But the problem says start==end covers nothing; filtering is natural. Let's evaluate performance overhead: For 200k non-zero, list comp with condition:
`[b[0] for b in bookings if b[0] < b[1]]` does for each: load b, subscript 0, subscript 1, compare, if true append. Two comps: 400k subscripts extra. Without condition: 200k subscripts each. Extra 200k subscripts and compares. 200k is small (~0.01s). Sorting same. So filtering okay. It also makes `n` positive intervals only. If all zero-length, no sort, return. Good. I lean to filter for max_overlap.

For count_active, filtering zero-length could also be natural. But if we filter, we need two list comps with condition. If all non-zero, extra overhead. If all zero-length, saves sort and bisect. Worst-case non-zero, overhead small. Could filter to ensure active nonnegative and maybe smaller lists. But count_active with zero-length already correct. Which is faster overall? Hard to say. For worst-case 200k non-zero, no filter likely faster. For all zero-length, filter faster. The limit worst-case likely non-zero. Use no filter for count_active.

For max_overlap, no filter worst-case non-zero slightly faster. But filtering overhead small. Negative intermediate not an issue. Keep no filter for consistency and speed.

But let's think: In max_overlap no filter, if all zero-length, active negative intermediate. While this is correct, it might be surprising. But final code no explanation. Fine.

Could there be a bug due to active negative and `best` 0, but if all zero-length and then a positive interval later, active may be negative at positive start time due to zero-length ends at same time? It will eventually become positive if actual active positive. Good.

Now, let's consider if `max_overlap` no filter with zero-length can cause `j` to advance past `i` and active negative, but `j` is global and never decreases. For later times, `i` increases, active may become positive. This is correct because `j` counts all ends <= current t, including zero-length ends at earlier times. `i` counts all starts <= current t. The difference is actual active at current t after all starts <=t. Good.

Now, let's think about if `j` can advance to n early (all ends <= current t), then for later starts active = i - n negative until i=n, final 0. If there are later starts after all ends, that would imply intervals with start > end? Not possible for positive intervals, but zero-length? If all ends <= t and later starts > t, those later starts must have ends >= start > t, so ends not <=t. Contradiction. With zero-length, later start at t2 has end t2, so end > t, so j not n. Thus active won't be negative for later actual positive. Good.

Now, let's consider if `max_overlap` no filter and all zero-length at increasing times: j advances one per start, active 0 each final. Good.

Now, let's think about if `count_active` no filter and all zero-length: `br(starts,q)-br(ends,q)` always 0 because starts and ends lists identical? If zero-length bookings have same start=end, the multiset of starts equals multiset of ends. Yes, because each zero-length contributes same value to both. If there are also positive, not identical. But zero-length cancel. Good.

Now, let's consider if `bookings` can contain start=end with different values, starts list and ends list have same multiset for those. Good.

Now, let's think about if there is any issue with using `bisect_right` on `ends` for count_active when ends list includes zero-length ends. Good.

Now, final code maybe without future import to keep simple. The prompt uses `int | None`, so environment 3.10. I can omit future. But including future doesn't hurt. Some style checkers may not like future import? no.

If we include future import, the type hint `int | None` is not evaluated, but if someone introspects annotations, they get strings. Not an issue.

Now, let's think about if the judge uses `python -m py_compile` on Python 3.8. Future import helps. Good.

Now, let's consider if `from __future__ import annotations` must be the first statement. It is. Good.

Now, let's think about if we should add `# type: ignore`? no.

Now, final answer. Ensure code block language python.

One more thought: In `max_overlap`, if we don't filter zero-length, `active` can be negative. Suppose best=0, active negative, then later active positive but less than actual maximum? It will update. Good. But what if active negative and then active positive but `best_time` set to a time where actual active is positive but not maximum, and later actual maximum occurs at a time with no starts? impossible. Good.

Now, let's consider if `max_overlap` should return earliest time at which maximum is reached, not earliest start time where active count (including intermediate) exceeds best. Since intermediate values are <= actual at same time, if intermediate exceeds best, actual at same time exceeds best, so time valid. If actual maximum first reached at time t, our loop will update at or before the last start at t. If it updates earlier within same t, time same. Good.

Now, let's think about if there is a time t with starts and ends where net change is positive, but the active count after all starts is M, and before processing starts at t active was M-1. Our loop may update at the last start. Good. If there are zero-length starts, the last start might be zero-length, but time same. Good.

Now, let's consider if there is a time t with starts and ends where net change is zero, but active count is M (same as previous). If M is maximum and first reached at t? It was already M before t, so earliest earlier. If previous active was M-1 and net zero? impossible net zero means active same as previous, so previous M. Good.

Now, let's think about if active count can jump by more than 1 at a time due to multiple starts. Our loop updates one by one, best_time t. Good.

Now, let's consider if `max_overlap` with no filter and zero-length can have active negative, and `best` 0, but if all active counts are 0, best_time None. Good.

Now, final.

Wait, one more potential issue: In `max_overlap`, using `for i, t in enumerate(starts, 1): while j < n and e[j] <= t: j += 1; active = i - j`. This computes `i - j` where `i` is the index in the sorted starts list, not necessarily the count of starts <= t if there are duplicate starts and we are before the last duplicate. We handled. But what about ends with time equal to t: j advanced to all ends <=t. Good. What about ends with time less than t that correspond to starts at t? Impossible start<=end, if start=t, end>=t. So no end < t for start t. But zero-length end=t. Good.

Now, let's think about if `j` can be advanced to include ends of intervals that start at the same t but are zero-length. Yes. This can make active negative for early starts at t. But final correct.

Now, let's consider if filtering zero-length would make `i - j` always nonnegative and maybe avoid a subtle issue with best update on intermediate values that are negative? No issue.

Now, let's think about if there is a case where intermediate active > best but final active at same time is lower because j advances later within the same time? j does not advance later within same time because while condition uses same t and j already at first end > t. For duplicate starts, t same, j fixed. Good.

Now, let's consider if starts list has duplicate t but ends list has some ends equal t that were not advanced because j < n and e[j] <= t, it advances all. Good.

Now, final code ready.

But let's revisit count_active: If `bookings` is large and `queries` is large, list comprehension with `br(st, q) - br(en, q)` calls `br` twice. Could we use `bisect_right` on a combined list of events to answer queries with one bisect? For each query, active = prefix sum of deltas at <=q. If we create events sorted by time with delta +1/-1 and prefix sums, then for each query need find position and prefix sum. Could use two lists of times and prefix sums, one bisect. But building prefix sums and events maybe more memory/time. Let's explore: events: for each booking, +1 at start, -1 at end. Sort events by time, combine deltas, prefix sums. For query q, active = prefix sum of deltas for times <=q? Since half-open, at time q, ends at q should be applied (delta -1) and starts at q applied (+1). If events sorted by time with combined delta, prefix sum up to time <=q gives active at q. Yes. Then count_active would require one bisect_right on event_times and lookup prefix. Building events: 400k deltas, sort 400k tuples or two lists? Could sort starts and ends and merge to build event_times and prefix. More work. But query time one bisect instead of two. For 200k queries, saves 200k bisects but adds building prefix. Might be faster? Let's analyze.

Current: sort starts (200k), sort ends (200k), 400k bisects.
Event prefix: sort starts, sort ends, merge to produce event_times (distinct times <=400k) and prefix_active list. Merge Python loop over 400k. Then for each query one bisect_right on event_times (200k*18=3.6M comparisons) and list lookup. Total: sorts 2, merge 400k Python, 200k bisects. Current: sorts 2, 400k bisects. Which is faster? Current has 400k bisects C, no merge. Event has 200k bisects C + 400k Python merge. Python merge likely slower than 200k C bisects? Maybe current faster. Also event prefix memory larger. Keep current.

Could use two bisects but maybe `bisect_right` on starts and ends can be replaced by one bisect on starts and one on ends. Fine.

Now, let's think about if `count_active` could use `bisect_right` on `starts` and `bisect_right` on `ends` but if queries are sorted, we could sweep with two pointers and answer in O(n+q) after sorting queries. Sorting queries 200k maybe comparable to 200k bisects. Current fine.

Now, let's consider if the judge's CPython has `bisect` pure Python because `_bisect` not available? In standard CPython, `_bisect` is built-in. Good.

Now, final answer.

One more check: The return type of `max_overlap` is `tuple[int, int | None]`. In Python 3.10, `tuple[int, int | None]` is valid. With future import, okay. If no future and Python 3.9, `int | None` TypeError. Include future.

Now, let's think about if `from __future__ import annotations` affects `bisect_right` import? no.

Now, final code block. Ensure no analysis outside.