We need answer with code block only. Need design Python module solution.py with count_active and max_overlap efficient for 200k bookings/queries, times large. Standard library only. Need under 2s CPython. Need think carefully.

We need implement:
- count_active(bookings, queries): for each query time, number of bookings covering it (start <= t < end). bookings half-open integer intervals. start<=end. start==end covers nothing.
- max_overlap(bookings): maximum number of bookings covering a single time, and earliest time at which max reached. If no booking covers any time return (0, None).

Constraints 200k each. Need O((n+q) log n) maybe okay in 2s? Python 200k log 200k ~ 3.6M operations, with bisect maybe okay if optimized. But count_active can be done by sorting starts and ends and for each query bisect_right starts - bisect_left ends? For half-open: active at t = #starts <= t - #ends <= t (since end <= t not active). If start==end, start<=t and end<=t cancel. So count = bisect_right(starts, t) - bisect_left(ends, t)? Wait ends: booking active if end > t. Number inactive due to end <= t. So active = #start <= t - #end <= t. #end <= t = bisect_right(ends, t). #start <= t = bisect_right(starts, t). Yes. For t integer. If start==end, both count if t>=start, cancel. If t < start no. Good.

Need sort starts and ends. For 200k, sorting two lists O(n log n). Then for each query two bisects. 400k bisects in C? bisect module implemented in Python? Actually bisect is C? In CPython _bisect C accelerator used. So fast. Sorting 200k ints fast. Should be under 2s likely.

max_overlap: Need maximum number of bookings covering a single time and earliest time. We can use sweep line over events. For half-open intervals, at a given time t, active count changes: starts add at start, ends remove at end. Need earliest time where max active. Since intervals integer but times large. We can sort events by time, with ends before starts at same time? For half-open, at time t, intervals with end == t are not active, intervals with start == t are active. So when processing time t, apply ends (decrement) then starts (increment), then active after events at t is count covering t. But if we want earliest time max reached, we need consider times where active count constant between event times. The maximum over all real/integer times? Problem says single time, bookings cover integer? It says times integers, query times integers. max_overlap: maximum number of bookings covering a single time, earliest time at which that maximum is reached. Since bookings cover time t when start <= t < end. It likely means any time (integer? It says times are integers between... but single time maybe integer? Need infer. If intervals are integer endpoints, active count changes only at endpoints. Earliest time at which max is reached: if max occurs over interval [a,b) after events at a, earliest time is a (integer). If no booking covers any time (all zero length or empty) return (0,None). If max=0? If bookings empty or all start==end, no time covered. But if some positive length, max>=1. Need earliest time. Sweep events: combine counts by time. At each unique time t, active_after = active_before + starts_at_t - ends_at_t? Wait active_before is count covering just before t (t-epsilon). At t, ends at t removed, starts at t added. Active covering t = active_before - ends_at_t + starts_at_t. If we process events sorted by time, with ends before starts, active after all events at t = active_before - ends + starts. That's count at t. Then max if active > best. Earliest time t. But what about max occurring before first event? active=0. If no positive intervals, best remains 0 None. If positive intervals, first start time will set best.

Need efficient event processing for 200k. Could create list of events (time, delta) where start +1, end -1, sort by time then delta? If sort by (time, delta) with -1 before +1, then process sequentially updating active and track max after each event? Need careful: If at same time multiple ends and starts, active after all events at that time is count at t. If we update one by one and track max after each event, with ends first (delta -1) then starts (+1), max after each start may be reached at t. But if multiple starts, after first start active maybe less than after all starts; max after last start. Earliest time t. If we track after each event, when active > best, set best_time = current event time. Since all events at same time, first time active exceeds best will be at t. Good. But if active decreases then increases at same time, max after all starts. Sorting by (time, delta) with -1 before +1 works. However if there are zero-length intervals start==end: event -1 and +1 at same time. If process end then start, active returns to previous. It won't create positive if previous 0. If previous active >0, zero-length interval doesn't change net but temporary? Actually at exact time t, zero-length covers nothing, so should not affect active. Processing end then start: active_before -1 +1 = active_before. If we track max after each event, after end active lower, after start active_before. No false max. If starts and ends at same time from different intervals, net correct. Sorting 400k tuples maybe memory/time okay? 400k tuples of 2 ints ~ maybe 30MB, sort okay maybe under 2s? Could be borderline but likely okay. But we can do more efficient using dict counts per time then sort keys? Number unique times up to 400k. Dict overhead high. Events list of tuples sort in C? Timsort on tuples compares first then second; okay. 400k sort maybe ~0.2-0.5s? Python object overhead maybe 1s. Need under 2s for largest inputs. Two functions separately? The limit says each function must finish under 2 seconds for largest inputs. So max_overlap with 200k bookings: 400k events sort. Should be okay in CPython? Need optimize.

Alternative for max_overlap: sort starts and ends separately, two-pointer sweep. This avoids 400k tuple sort? Sort two lists of 200k ints (faster than tuple sort). Then sweep: i over starts, j over ends. At each next event time = min(next_start, next_end). Need apply all ends at time then all starts at time. active += starts_count - ends_count. Track max. This uses two sorted int lists and while loops. Sorting two int lists likely faster and less memory than events. Need implement carefully for earliest time.

Pseudo:
def max_overlap(bookings):
    if not bookings: return (0, None)
    starts=[]; ends=[]
    for s,e in bookings:
       if s < e: # only positive length? zero length doesn't affect max or earliest? It covers nothing, can ignore for max. But if all zero, return 0 None. Ignoring zero length okay.
          starts.append(s); ends.append(e)
    if not starts: return (0,None)
    starts.sort(); ends.sort()
    i=j=0; n=len(starts); active=0; best=0; best_t=None
    while i<n:
       ns = starts[i]; ne = ends[j]
       if ns < ne:
          t=ns
          # no ends at t? since ns<ne, ends at t none (ends sorted, ne>t)
          # process all starts at t
          while i<n and starts[i]==t: i+=1; active +=1? Could count.
          # active after starts
          if active > best: best=active; best_t=t
       elif ns > ne:
          t=ne
          # process all ends at t
          while j<n and ends[j]==t: j+=1; active -=1
          # active after ends; max cannot increase, no need update best (unless best initial? no)
       else: # ns == ne
          t=ns
          # process ends first then starts
          while j<n and ends[j]==t: j+=1; active -=1
          while i<n and starts[i]==t: i+=1; active +=1
          if active > best: best=active; best_t=t
    return (best, best_t)

But this loops per event group. Need ensure active never negative? If ends at time before any start? For valid intervals start<=end, an end time can be less than first start? Example interval [0,10], start 0 end 10. first event start. For zero length ignored. For positive intervals, every end has corresponding start <= end, so before processing end at t, its start processed (unless start==end ignored). active nonnegative. But if multiple intervals, okay.

Can optimize by counting group sizes instead of increment per item? While loops still iterate each start/end once. 400k iterations okay. But Python while with per-item active +=1 maybe okay. Could use bisect to find group end? For each group, use while to advance; total 400k. Fine.

But we can do even simpler: create events as two arrays and use bisect? No.

Need count_active: Could use starts and ends sorted. But if called separately, sorting each time. If both called in tests maybe separate. Need module functions. Could cache? Not necessary. But maybe if both called with same bookings, could reuse? Not required. But to be safe, no global state? Could implement helper to sort. But count_active needs starts and ends. max_overlap can ignore zero-length. For count_active, zero-length intervals cancel, can include or ignore. If ignore zero-length, active count same. Could filter s<e to reduce. But filtering adds loop. We need build lists anyway. For count_active, if we filter zero-length, starts/ends smaller. Good.

Potential issue: count_active with queries unsorted. We can answer each query via bisect. 200k queries * 2 bisects. _bisect C fast. But Python loop 200k with function calls maybe ~0.1-0.2s? Actually 400k bisect calls maybe ~0.2-0.4s. Sorting 200k ints ~0.05? Overall okay.

Could optimize count_active by sorting queries and sweeping to O((n+q) log n) but with one sort of queries and linear sweep, maybe faster than 400k bisects? Let's compare. Sorting queries 200k ints plus sweep. Need output in original order. Could sort query indices or pairs. But 400k bisects in C likely very fast; Python loop 200k. Sorting queries also C but then Python loop over sorted queries and output assignment. Which is faster? Bisect method: for t in queries: res.append(bisect_right(starts,t)-bisect_right(ends,t)). 200k iterations, each two C calls. Sweep: sort queries (C), then iterate sorted queries, advance starts/ends pointers. But need handle duplicate queries and output order. Could create order = sorted(range(q), key=queries.__getitem__) (Python key calls? maybe slower) or pairs = sorted((t,i) for i,t in enumerate(queries)) (tuple sort). Then sweep. Might be more Python overhead. Bisect likely simpler and fast.

But under 2 seconds CPython: 200k bookings, 200k queries. Building starts/ends: loop 200k. Sorting two lists. 400k bisect. Should be well under 2s on modern. Need ensure not using typing slow? Fine.

Potential hidden issue: times can be negative. bisect works.

Need return list[int]. Use local variables for speed.

Let's think about max_overlap earliest time. Need define "earliest time at which that maximum is reached". If maximum active count occurs over an interval [t, next_event), earliest is t. Our sweep updates after processing starts at t. Good. What if maximum is 0 and no booking covers any time: return (0,None). If bookings positive but max maybe 0? impossible. If all zero length, starts empty return (0,None). If some positive, best set at first start. Good.

But consider intervals: [1,2], [2,3]. At t=1 active 1 best=1 t=1. At t=2 process end [1,2] active 0, start [2,3] active 1. active not > best, best_t remains 1. Earliest max 1. Good.

Consider [1,3], [2,4], [2,3]. Max 2 at t=2. Sweep: t=1 active1 best1; t=2 ends none? ends at 3,4; starts two active3? Wait [1,3] active, [2,4], [2,3] => active 3? Actually max 3 at t=2. best t=2. Good.

Consider same time ends and starts: [1,2] x10, [2,3] x10. Max 10 earliest 1. Sweep t=1 active10 best10 t=1; t=2 ends 10 active0 starts10 active10 not >. Good.

Consider [1,2] x10, [2,3] x11. Max 11 at 2. t=1 best10; t=2 active0 then 11 > best => t=2. Good.

Consider zero-length [2,2] plus [1,3]. Ignored zero. Max 1 at 1. If not ignored, events at 2 end then start no net. If active before 1, zero doesn't increase. Good.

Could max_overlap be computed using starts/ends sorted and a formula? Need earliest. Sweep fine.

Potential performance of max_overlap two-pointer with while loops per item. Could optimize group counting using bisect_right to skip groups? For each group, find next distinct time. But while loops total 400k, okay. However Python while per item may be slower than C bisect? 400k is small. Sorting dominates.

But we can implement max_overlap using event deltas in a dictionary? No.

Need consider memory: bookings list of tuples 200k. We create starts, ends lists. For count_active, two lists of ints. For max_overlap, two lists. Fine.

Could use array module? Not needed.

Need code only. But let's thoroughly verify correctness and edge cases.

count_active:
```
from bisect import bisect_right

def count_active(bookings, queries):
    starts=[]; ends=[]
    for s,e in bookings:
        if s < e:
            starts.append(s); ends.append(e)
    starts.sort(); ends.sort()
    br = bisect_right
    return [br(starts, t) - br(ends, t) for t in queries]
```
Is it correct to ignore s==e? Yes covers nothing. If s<e only. If s==e, start and end same; including would cancel for all t? For t < s no; t >= s both bisect_right include, cancel. So ignoring okay.

But wait: if s<e but e can be negative? fine.

Could use bisect_right for ends? Active = #start <= t - #end <= t. For end == t, not active, so subtract. bisect_right(ends,t) counts end <= t. Good. For start == t, active, bisect_right(starts,t) counts start <= t. Good.

Alternative: #end > t = len(ends)-bisect_right(ends,t). active = bisect_right(starts,t) - bisect_right(ends,t). Yes.

Test: booking (0,1), query 0: starts [0] br=1, ends [1] br=0 =>1. query1: br starts=1, ends=1 =>0. query -1:0-0=0.

Multiple: (0,2),(1,3). t=1: starts<=1:2, ends<=1:0 =>2. t=2: starts<=2:2, ends<=2:1 =>1. Good.

max_overlap:
```
def max_overlap(bookings):
    starts=[]; ends=[]
    for s,e in bookings:
       if s < e:
          starts.append(s); ends.append(e)
    if not starts: return (0, None)
    starts.sort(); ends.sort()
    n=len(starts)
    i=j=0
    active=0
    best=0
    best_t=None
    while i < n:
       ns = starts[i]
       ne = ends[j]
       if ns < ne:
          t = ns
          # count starts at t
          # Could do while i<n and starts[i]==t: i+=1
          # active += count
          # To reduce Python operations, use while with local list
          while i < n and starts[i] == t:
              i += 1
              active += 1
          if active > best:
              best = active; best_t = t
       elif ns > ne:
          t = ne
          while j < n and ends[j] == t:
              j += 1
              active -= 1
       else:
          t = ns
          while j < n and ends[j] == t:
              j += 1
              active -= 1
          while i < n and starts[i] == t:
              i += 1
              active += 1
          if active > best:
              best = active; best_t = t
    return (best, best_t)
```
Need ensure j < n in ns > ne branch. Since i<n, there is at least one end not processed? Could j==n? If all ends processed but starts remain? Is that possible? For valid intervals, number of starts processed <= number of ends processed? At any point before all starts processed, there must be an end remaining? Suppose intervals [0,10], [1,2]. After processing start 0, start1, end2, active1, i=2 n, loop ends. j=1 n=2. If i<n, j<n? Consider [0,100], [10,20], [20,30]. Process start0, start10, end20, start20? At t=20 equal, process end20 and start20. After that i=3? n=3, done. If i<n, there is at least one unprocessed start. Its end >= start, not processed yet? Could its end have been processed earlier? No end time >= start, if start unprocessed then end not processed (unless zero length ignored). So j<n. Good.

But in ns > ne branch, active may become negative if processing ends before starts at same time? We only enter ns > ne, so no starts at ne. All ends at ne correspond to intervals started earlier, active enough. Good.

Potential performance: In branches, while loops increment active per item. Could optimize by counting group length using a while that just advances i, then active += i - old_i. This reduces active updates? Still loop to advance. Could use `while i < n and starts[i] == t: i += 1` then `active += i - old_i`. That avoids active +=1 each iteration, maybe faster. Similarly ends. Let's implement:
```
old_i = i
while i < n and starts[i] == t: i += 1
active += i - old_i
```
For ends:
```
old_j = j
while j < n and ends[j] == t: j += 1
active -= j - old_j
```
This is better. But while condition checks list each time. Could use `bisect_right` to find group end in C: `i = bisect_right(starts, t, i)`; active += i - old_i. That might be faster for large groups but calls C. For each distinct time, up to 400k groups if all distinct. 400k bisect calls maybe more than while? If all distinct, while one iteration each, bisect log n each -> slower. So while per item is okay. But if many duplicates, while per item still total n. Good.

Could use `itertools.groupby`? Slower.

Could use event list sort and single loop maybe simpler. But two sorted lists likely faster.

Need think about CPython 2 seconds. Sorting 200k ints twice ~0.05-0.1s each? Actually sorting 200k random ints ~0.05? Maybe 0.1. Building lists ~0.02. Sweep 400k loops ~0.05. Total <0.5. count_active: building, sorting, 400k bisect calls. _bisect C each maybe ~0.2 micro? Actually bisect in C does ~18 comparisons of Python ints, each comparison C API. 400k*18=7.2M comparisons, maybe 0.5s. Python list comprehension 200k ~0.02. Total maybe 1s. Good.

But if environment slow, still likely under 2.

Could further optimize count_active by sorting queries and sweeping, avoiding 400k bisect. Let's evaluate. Suppose 200k queries. Sweep method:
- Build starts, ends sorted.
- Create `order = sorted(range(len(queries)), key=queries.__getitem__)`. This calls key function 200k times (C? list.__getitem__ is C, but key calls Python? Actually key function is C method, called 200k times, okay). Sort indices by query values. Or `pairs = sorted((t, i) for i, t in enumerate(queries))` creates 200k tuples, sort compares tuples. Might be memory/time. Then sweep:
```
res=[0]*q
i=j=0
active=0
for idx in order:
   t=queries[idx]
   while i<n and starts[i] <= t: i+=1; active+=1? But need process ends <=t too.
```
Need maintain active as t increases: active = #starts <= t - #ends <= t. For sorted queries, advance starts while <=t, ends while <=t. But if t decreases? sorted ascending. Good. For each query, while loops total n starts + n ends. Then res[idx]=active. This uses Python while per start/end (400k) plus sorted indices. No bisect. Might be faster or slower. Sorting indices with key may be ~0.1-0.2s. While loops 400k. Bisect method uses C comparisons 7M. Hard to know. Bisect simpler and likely fast. But if queries unsorted and many, bisect C is robust.

Could optimize count_active using `bisect_right` local and list comprehension. Good.

Potential issue: `list[tuple[int, int]]` type hints require Python 3.9? `int | None` requires 3.10. The prompt uses that. We can include from __future__? Not needed if 3.10. But to be safe, can omit type hints or use `from __future__ import annotations`? They ask implement signatures. We can include type hints. If environment Python 3.9, `int | None` fails at function definition unless future. But prompt likely 3.10+. To be safe, add `from __future__ import annotations` so annotations are strings and `int | None` okay in 3.9? PEP 604 syntax in annotations with future is allowed? In Python 3.9, `from __future__ import annotations` makes annotations not evaluated, but syntax `int | None` is still parsed? Python 3.9 parser doesn't support `|` for types? Actually PEP 604 is syntax? It is just binary or expression, valid syntax in all versions? `int | None` is a valid expression (or operator) at runtime, but as annotation without future it evaluates `int.__or__(None)`? In 3.9, `int | None` raises TypeError? With future, not evaluated, but parser accepts binary or. So okay. But `list[tuple[int,int]]` requires 3.9. Fine. Could avoid annotations to maximize compatibility. But prompt specifies. I can include `from __future__ import annotations` and type hints. But code block only. Standard library only.

Need consider if `bookings` is not list but iterable? Type says list. We can iterate. If we need len? no.

Could there be 200k bookings and 200k queries, times up to 1e9. Active count up to 200k fits int.

Let's think about max_overlap earliest time if maximum occurs at a time that is not an endpoint? Active count constant between endpoints, earliest is left endpoint after events. Our sweep captures at start times. What if maximum occurs before first start? active 0. If no positive intervals, return None. If positive, max >0 at some start. Good.

What if maximum is reached at time t where only ends occur? Active decreases, so cannot reach new max at t (after ends) compared to before t. But if best was lower? Active before t would have been higher, so best already at least that. If best initial 0 and active before t positive, best set earlier. So no need update after ends. Good.

What if at same time ends and starts, active after ends lower, after starts higher. We update after starts. Good.

Could there be a case where active after starts at t is not the count covering t because some starts at t from zero-length? We ignore zero-length. Good.

Now, maybe max_overlap can be computed from count_active? No.

Need ensure no global mutable state.

Let's consider using `array('q')` for memory? Not needed.

Potential micro-optimizations:
- In count_active, if not queries: return [] quickly. But list comprehension handles.
- If not bookings: return [0]*len(queries). But building empty lists and bisect works. Could shortcut to avoid sorting.
```
def count_active(bookings, queries):
    if not queries: return []
    starts=[]; ends=[]
    for s,e in bookings:
       if s < e: ...
    if not starts: return [0]*len(queries)
    starts.sort(); ends.sort()
    br=bisect_right
    return [br(starts, t) - br(ends, t) for t in queries]
```
This avoids bisect if no positive bookings. Good.

- In max_overlap, if not bookings: return (0,None). But need filter zero. Could first pass build lists. If no starts return.

Could combine building starts/ends with list comprehensions? `starts = [s for s,e in bookings if s < e]` and `ends = [e for s,e in bookings if s < e]` iterates bookings twice. One loop better. But list comprehension in C? Actually comprehension loop in Python but optimized. Two comprehensions may be faster than manual append? It iterates twice. For 200k, maybe okay. One loop with append maybe similar. Could do:
```
starts = []
ends = []
append_s = starts.append
append_e = ends.append
for s,e in bookings:
    if s < e:
        append_s(s); append_e(e)
```
Local append speeds. Good.

For max_overlap, same.

Could use `starts = [s for s, e in bookings if s < e]` then `ends = [e for s, e in bookings if s < e]`. This is two passes but list append in comprehension is optimized. Which is faster? One pass with local append likely okay. Two passes over 200k tuples maybe small. But one pass avoids second tuple unpack. Use one pass.

Potential issue with negative times and sorting: fine.

Let's test mentally max_overlap with all zero length:
bookings=[(5,5),(1,1)] -> starts empty -> (0,None). Good.

Empty bookings: (0,None). count_active empty: starts empty -> [0]*len(queries). Good.

Queries empty: count_active returns [] even if bookings large? Our shortcut if not queries return [] before building starts? We can check first to save. But if queries empty, no need process bookings. Good.
```
def count_active(bookings, queries):
    if not queries: return []
    ...
```
But if queries is not list but iterable, `if not queries` may fail? Type list. Fine.

For max_overlap, if bookings empty, return. But if bookings is generator, `if not bookings` may be false? Type list. Fine.

Need think about input size and recursion? none.

Now, is there any requirement that module saved as solution.py and reply one code block containing complete file, nothing else. So final should be:
```python
from __future__ import annotations
from bisect import bisect_right

...
```
No explanations.

Let's consider if using `from __future__ import annotations` is okay. It must be first statement after docstring/comments. We can omit docstring. Code block only.

Potential hidden tests: They may call functions with `bookings` as tuple of tuples, `queries` as tuple. Our `if not queries` works for tuple. `len(queries)` works. Iteration works. Type hints not enforced.

Potential hidden tests: large number of duplicate times. Our max_overlap while loops group. Good.

Let's examine max_overlap two-pointer more rigorously.

We have sorted starts S, ends E, length n (positive intervals). We maintain i = number of starts processed, j = number of ends processed. active = i - j? Actually active = processed starts - processed ends. Initially 0. At each step choose t = min(S[i], E[j]). If S[i] < E[j], no ends at t, process all starts at t: i' = first >t. active = i' - j. This equals count covering t? All processed starts have start <= t. All processed ends have end < t? Since E[j] > t, processed ends have end < t (because sorted and j points to first unprocessed >? We process groups exactly; if E[j] > t, all processed ends < t). So active = #start <=t - #end <t. But for count at t, need #end <=t. Since no ends at t, #end <t = #end <=t. Good. If S[i] > E[j], process ends at t: j' first >t. active = i - j'. Processed starts have start < t? Since S[i] > t, all processed starts < t. Count at t would be #start <t - #end <=t = active. But we don't update best. Could active be max at t? It is lower than before ends, so no. If S[i] == E[j] = t, process ends at t then starts at t. After ends: active = i - j' where i processed starts <t (since S[i]==t unprocessed), j' processed ends <=t. After starts: active = i' - j' where i' processed starts <=t. This equals #start <=t - #end <=t = count at t. Good. Update best.

Earliest: We update only when active > best, not >=. Thus first time max reached kept. If active equals best at earlier time, keep earlier. If active > best at t, set t. Since times processed ascending, earliest. Good.

What if best=0 and active after starts at first t =0? Could happen if starts and ends same time? But positive intervals start<end, first event must be a start (minimum start < its end; could there be an end smaller than all starts? No, each end > start, so min end > min start? If multiple, min end could equal min start? For positive interval start<end, min end > its start, but another interval could start later and end at min start? end > its start, so end > start >= min start? If start > min start, end > min start. So min end > min start. Thus first event start, active >=1. Good.

Now, could active become negative in equal branch if many ends at t and few starts, but active before t includes those ending intervals, so nonnegative. Good.

Potential optimization: Use `while i < n:` and inside use `if starts[i] < ends[j]:` etc. Need ensure `ends[j]` valid. We argued j<n if i<n. But in equal branch after processing starts, i may become n, loop ends. In ns<ne branch after processing starts, i may become n, loop ends; j may be n? no matter. In ns>ne branch after processing ends, j may become n? Could i still <n? Suppose all remaining starts have start > all ends? But each remaining start has an end >= start, so if j==n all ends processed, no remaining starts possible. So j<n. Good.

Let's think about using `bisect_right` in count_active with filtered zero-length. If all bookings zero, starts empty, return zeros. Good.

Could there be bookings with start > end? Prompt says assume start <= end. No need handle.

Now, maybe they expect `max_overlap` to return earliest integer time, but if intervals are half-open integer, active count can change at integer endpoints. If maximum occurs over [1,2) and [2,3) with same max, earliest 1. Good. If maximum occurs at a single integer time? Since half-open, active count at exact integer t. It can be max only at t if starts at t and ends at t+? Actually if max only at t and not after, e.g., intervals [1,2] and [2,3]? max 1 at 1 and 2, earliest 1. To have max only at t, need starts at t and ends at t+? It persists until next end. If next end = t? impossible positive. So max always over interval [t, next_event) with positive length. Earliest t. Good.

Now, consider if times are integers but "single time" could be any real number. Half-open intervals with integer endpoints: active count constant on real intervals between endpoints. Earliest real time where max reached would be same left endpoint (integer). If max occurs at a point? Half-open no isolated points except endpoints where starts add and ends remove; count at exact endpoint after events. It persists to right until next event. So same.

Now, let's consider alternative using difference array with coordinate compression? Not needed.

Potential issue: Python's sort of ints with negative large okay.

Now, final code. Need maybe include `__all__`. Not necessary.

Let's write optimized code:
```
from __future__ import annotations

from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    if not queries:
        return []
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append
    for s, e in bookings:
        if s < e:
            append_start(s)
            append_end(e)
    if not starts:
        return [0] * len(queries)
    starts.sort()
    ends.sort()
    br = bisect_right
    return [br(starts, t) - br(ends, t) for t in queries]

def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append
    for s, e in bookings:
        if s < e:
            append_start(s)
            append_end(e)
    if not starts:
        return (0, None)
    starts.sort()
    ends.sort()
    n = len(starts)
    i = 0
    j = 0
    active = 0
    best = 0
    best_time = None
    while i < n:
        ns = starts[i]
        ne = ends[j]
        if ns < ne:
            t = ns
            old_i = i
            while i < n and starts[i] == t:
                i += 1
            active += i - old_i
            if active > best:
                best = active
                best_time = t
        elif ns > ne:
            t = ne
            old_j = j
            while j < n and ends[j] == t:
                j += 1
            active -= j - old_j
        else:
            t = ns
            old_j = j
            while j < n and ends[j] == t:
                j += 1
            active -= j - old_j
            old_i = i
            while i < n and starts[i] == t:
                i += 1
            active += i - old_i
            if active > best:
                best = active
                best_time = t
    return (best, best_time)
```

Check `ends[j]` when j==n? We argued no. But let's test a scenario: bookings = [(0,1), (0,1)]. n=2. i=0,j=0, ns=0,ne=1 -> process starts i=2 active2 best. loop ends. j=0. okay.
bookings = [(0,1),(1,2)]. i=0,j=0 ns0 ne1 -> i=1 active1 best. loop i=1<n, ns=starts[1]=1, ne=ends[0]=1 equal -> process ends j=1 active0, starts i=2 active1, no update. done.
bookings = [(0,2),(1,2)]. i0 j0 ns0 ne2 -> i1 active1 best. i1 ns1 ne2 -> i2 active2 best t1. done. j0. okay.
bookings = [(0,1),(2,3)]. i0 j0 ns0 ne1 -> i1 active1 best. i1 ns2 ne1 -> ns>ne process ends j1 active0. i1 ns2 ne=ends[1]=3 -> process start i2 active1. done. j1. okay.

What if there are ends at time before any start due to invalid? not.

Potential micro: In `ns > ne` branch, after processing ends, active may be 0. If best still 0? Could this happen if first event is end? invalid. If best 0 and active 0, no best_time. But if there are positive intervals, best set at first start before any end. Good.

Now, could `max_overlap` be further optimized by using `starts[i]` and `ends[j]` local variables? Already local.

Potential issue with `from __future__ import annotations` and `list[tuple[int, int]]` in Python 3.8? `list` subscriptable from 3.9. If 3.8, fails even with future? Syntax `list[tuple[int,int]]` is valid expression? In 3.8, `list` is not subscriptable at runtime, but with future annotations not evaluated, so okay? But `tuple[int,int]` also not evaluated. Parser accepts subscript. So maybe okay. But `int | None` in 3.8 with future not evaluated, parser accepts. So fine. But if no future, 3.8 fails. We include future.

But some judges use Python 3.10, no issue.

Could avoid type hints to be safe. But prompt asks signatures. I can include future.

Now, think about if `queries` is a generator. `if not queries` on generator always True? Actually generator truth value True, but `len(queries)` fails. Type list, so okay. If they pass tuple, len works. If they pass range, len works. If they pass generator, not. Not required.

Now, let's consider if count_active can be made faster using `bisect_right` from `_bisect`? Import `bisect_right` uses C if available. Good.

Potential hidden performance issue: list comprehension with two bisect calls per query may be slower than a for loop with local variables? List comprehension is faster. But it calls `br` twice. Could use `map`? no.

Could precompute if queries sorted? no.

Alternative count_active using sweep might be more predictable under 2s? Let's benchmark mentally. 400k bisect calls: each bisect_right in C loops ~18 iterations, each iteration does PyObject_RichCompareBool? For ints, C-level compare. 7.2M comparisons. 7M C API calls maybe ~0.3-0.5s. Python list comprehension 200k iterations ~0.01-0.02? Actually 200k Python loop ~0.01? More like 0.02-0.05. Sorting 200k ints ~0.05-0.1. Building ~0.03. Total <1. Good.

Sweep count_active: sorting queries indices maybe 0.1, while loops 400k Python iterations ~0.05, output assignment. Similar. Bisect simpler.

But if queries length 200k and bookings 200k, count_active with bisect does not sort queries, so if queries unsorted no extra sort. Good.

Now, max_overlap with two sorted lists: sorting two lists of 200k ints. Could we compute max_overlap using starts/ends and a single pass with `bisect`? Our sweep Python while per item. 400k iterations. Good.

Could use event list of deltas and sort: 400k tuple sort maybe slower. Two int sorts better.

Now, let's think about possible integer overflow? Python no.

Now, final answer must be one Python code block containing complete file, nothing else. So no text outside. Ensure code block language python.

Double-check PEP 604 with future: In Python 3.9, `from __future__ import annotations` must appear at top. It does. Then `def max_overlap(...) -> tuple[int, int | None]:` annotation is string, not evaluated. Good.

But if judge uses Python 3.7, `list[tuple[int,int]]` syntax? Subscripting built-in `list` is syntax valid, but `tuple[int,int]` valid syntax. Future prevents evaluation. So okay. But `from __future__ import annotations` exists. Good.

Now, consider if they execute `solution.py` and then import functions. No side effects.

Potential issue: `if not queries:` for list of queries works. If queries is empty list, returns []. If queries is None? not.

Potential issue: `len(queries)` if queries is a list, okay. If queries is a tuple, okay. If queries is a generator, fails. Could avoid len by `[0 for _ in queries]` but then consumes. Not needed. To be more generic, we could not shortcut with len? But type list. Fine.

Could we avoid filtering zero-length in count_active? If we filter, `starts` and `ends` lengths equal. Good.

Now, let's prove count_active with zero-length ignored: For any booking with s==e, it covers no t, so ignoring doesn't change count. For s<e, formula. Good.

Now, let's think about max_overlap if there are zero-length bookings and no positive: return (0,None). If zero-length at time earlier than positive start, should earliest max be positive start, not zero time. Ignoring zero correct. If zero-length at time earlier and max=0? But if positive exists max>0. If no positive, no time covered, return None, not earliest zero time. Good.

Now, maybe "If no booking covers any time" includes empty bookings and all zero-length. Good.

Now, let's consider if maximum overlap is 0 but there are zero-length bookings at time 5. They cover nothing, so return None. Good.

Now, possible alternative interpretation: A booking with start == end covers nothing, but max_overlap if all zero should return (0, None). Good.

Now, let's think about concurrency? no.

Now, maybe they require each function under 2 seconds for largest inputs in CPython. Our functions allocate lists. Good.

Could there be memory limit? Not specified. 200k tuples input plus two int lists ~ 2*200k*28 bytes = 11.2MB plus list pointers 3.2MB each, total ~20MB. Fine.

Now, let's consider using `sys.setrecursionlimit` no.

Now, final code can include comments? It's okay. But "nothing else" means code only. Comments inside code okay. Could omit comments for brevity.

Let's maybe include a small helper to build starts/ends to avoid duplication? But function calls overhead? Could define `_split(bookings)` returning starts, ends. But then count_active and max_overlap call. Helper loop. Fine. But duplicating code okay. Helper may be cleaner. However, if helper returns lists, no issue. But for performance, inline maybe slightly faster. Duplicated code acceptable.

Could use `starts = [s for s, e in bookings if s < e]` and `ends = [e for s, e in bookings if s < e]` in helper. Let's compare one-pass vs two comprehensions. One-pass with append local is fine.

Potential micro-optimization in max_overlap: Instead of while loops per item, use `while i < n and starts[i] == t: i += 1` which does Python loop. If all starts distinct, 200k iterations. Fine. If all same, 200k iterations in one group. Fine.

Could use `i = bisect_right(starts, t, i)` for group, which is C and may be faster even for distinct? For distinct, each group one item, bisect_right with lo=i, hi=n, value=starts[i]. It will find i+1 in log(n-i) comparisons, so 200k*18=3.6M C comparisons, maybe similar to while 200k Python iterations. Python iterations are slower, so bisect might be faster for distinct? But for groups, bisect also log. However, calling bisect 200k times (function call overhead) vs 200k Python loop iterations. Which is faster? Hard. While loop per item is simple but Python bytecode per item. 400k Python iterations is not much. Bisect 400k calls maybe more overhead. Keep while.

Could use `itertools`? no.

Now, let's test max_overlap with random small by brute mentally? We can reason.

Brute for integer times? Since endpoints large, but max over all times. Sweep standard.

Now, one subtlety: For half-open intervals, at time t, intervals with end == t are inactive, start == t active. Our sweep processes ends before starts at same time. Good. But in `ns < ne` branch, if there are ends at t? No, because ne is smallest unprocessed end. If ns < ne, no unprocessed end <= ns. Processed ends are < ns. Good.

In `ns > ne` branch, if there are starts at t? No, because ns smallest unprocessed start > ne. Processed starts < ne. Good.

In equal, process ends then starts. Good.

Now, what about multiple events at same time and best update after starts. Suppose active before t = 5, ends=3, starts=1 => active after=3. Max before t was 5, best already >=5. No update. Suppose active before=5, ends=0, starts=1 => active after=6, update t. Good. Suppose active before=5, ends=3, starts=5 => active after=7, update t. Good.

Now, if active before=0, ends? invalid. Good.

Now, consider if best_time should be earliest time at which maximum is reached, not necessarily an integer? If max occurs over interval (a,b) but not at a due to half-open? Example intervals: [0,1) and [1,2) no max overlap 1 at 0 and 1. If an interval starts at 1 and another ends at 1, at t=1 active after events. It is reached at 1. Good. If max occurs only for t in (1,2) but not at 1? With half-open integer endpoints, if starts at 1, active at 1. If no start at 1, active constant from previous event. So earliest is event time. Good.

Now, let's think about if times are integers and query times integers, but max_overlap "single time" maybe integer time only. Then active count at integer t. Our sweep considers event times (integers). If max occurs between integer endpoints? Endpoints integers, active count constant on intervals between integers. If max occurs at non-integer but not at integer? Example interval [0,1) covers non-integer 0.5 and integer 0. So if covers any non-integer, covers start integer. If interval [0,0) covers nothing. So max over all times equals max over integer times? For integer endpoints, any interval covering a real t has start <= t < end. Since start integer, start <= floor(t) < end? If t not integer, floor(t) >= start and floor(t) < end? If end integer and t<end, floor(t) <= end-1 < end. So integer floor(t) covered. Thus max over real equals max over integers, earliest integer maybe start. Good.

Now, potential issue with `bisect_right` for count_active if starts/ends are lists of Python ints. Good.

Now, maybe we can use `bisect` module's `bisect_right` with `lo` and `hi`? no.

Now, final answer. But before final, let's consider if there is a more optimal count_active using difference events and sorting queries that might be required under 2s if bisect too slow? Let's estimate more accurately. CPython 3.11 on modern CPU: sorting 200k ints ~0.04s? Actually `timeit` sort 1M ints ~0.3s, 200k ~0.05. Bisect 400k calls: each call C function overhead ~50ns? No, Python C function call ~100ns? Actually ~100-200ns? 400k ~0.08s. Each bisect loop 18 iterations, each iteration C compare ~50ns? 7.2M ~0.36s. Total maybe 0.5s. Good.

On slower judge, 2s enough.

Now, one possible hidden issue: The input `bookings` may be a list of lists, not tuples. Unpacking works. Type hint tuple but okay.

Now, code style. Use `def count_active(bookings, queries):` without type hints to avoid any compatibility? But prompt explicitly gives signatures. I can include type hints with future. Good.

Now, let's think about if `from __future__ import annotations` is considered standard library? yes.

Now, final code block. Ensure no trailing explanation.

Double-check syntax:
```
from __future__ import annotations

from bisect import bisect_right

def count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]:
    if not queries:
        return []
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append
    for s, e in bookings:
        if s < e:
            append_start(s)
            append_end(e)
    if not starts:
        return [0] * len(queries)
    starts.sort()
    ends.sort()
    br = bisect_right
    return [br(starts, t) - br(ends, t) for t in queries]

def max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]:
    starts = []
    ends = []
    append_start = starts.append
    append_end = ends.append
    for s, e in bookings:
        if s < e:
            append_start(s)
            append_end(e)
    if not starts:
        return (0, None)
    starts.sort()
    ends.sort()
    n = len(starts)
    i = 0
    j = 0
    active = 0
    best = 0
    best_time = None
    while i < n:
        ns = starts[i]
        ne = ends[j]
        if ns < ne:
            t = ns
            old_i = i
            while i < n and starts[i] == t:
                i += 1
            active += i - old_i
            if active > best:
                best = active
                best_time = t
        elif ns > ne:
            t = ne
            old_j = j
            while j < n and ends[j] == t:
                j += 1
            active -= j - old_j
        else:
            t = ns
            old_j = j
            while j < n and ends[j] == t:
                j += 1
            active -= j - old_j
            old_i = i
            while i < n and starts[i] == t:
                i += 1
            active += i - old_i
            if active > best:
                best = active
                best_time = t
    return (best, best_time)
```

Potential bug: In `ns > ne` branch, after processing ends, it's possible that `i` still points to a start with same time as `ne`? No, ns > ne, so starts[i] > ne. But there could be later starts at ne? No sorted, if first unprocessed start > ne, all unprocessed starts > ne. Good.

Potential bug: In equal branch, after processing ends, `j` may become n. Then process starts. Fine. After processing starts, i may become n. Loop ends. If j==n and i<n? Could that happen? Suppose equal t, process all ends (j=n), but there are starts at t (i<n). After starts, i may still <n if more starts >t? But if j==n, all ends processed. Can there be starts >t with no ends? No, each start has an end > start > t, so there would be unprocessed ends >t, contradiction j==n. Unless those starts are zero-length ignored. So no. But even if i<n and j==n, next loop `ne=ends[j]` IndexError. But impossible for valid positive intervals. Let's prove: At any point, number of unprocessed starts = n-i, unprocessed ends = n-j. Since each unprocessed start has an unprocessed end (its end >= start, and if end == start ignored; if end > start, not processed because if end processed, its start would have been processed earlier? Could an end be processed before its start? No, start < end, so start time earlier or equal? start<end, so start processed before end. Thus if start unprocessed, its end unprocessed). Therefore n-i <= n-j => j <= i. If i<n, j<n. Good.

Now, consider if `bookings` contains positive interval with start=end? ignored. Good.

Now, maybe max_overlap can be simplified using `events = []` and sort, but current fine.

Let's think about if `active` can be computed as `i - j` instead of maintaining, to avoid active updates? At group, after advancing i/j, active = i - j. Since i and j are counts processed. We could just use `active = i - j` after each group. That might be simpler and avoid active variable updates? But i and j are indices, active = i - j. In ns<ne branch after i advanced, active = i - j. In equal after both, active = i - j. In ns>ne, active = i - j. We can eliminate active variable and use `i - j` for best. But i and j are Python ints, subtraction each update. Current active update uses group count. Both fine. Using i-j may be less error-prone. For best update: `if i - j > best`. But in ns<ne branch, j unchanged. In equal, after both. Could do. But active variable okay.

Potential micro: `active += i - old_i` and `active -= j - old_j` is fine.

Now, consider if there are many groups and active variable update per group, not per item. Good.

Now, let's think about if `starts[i] == t` while loop can be optimized by using `while i < n:` and break? Current fine.

Potential issue with local variable `t` in ns>ne branch unused except for while condition. We need t. Good.

Now, final. But let's also consider a possible alternative for count_active: If queries length huge and bookings small, bisect fine. If bookings huge and queries small, building/sorting dominates. Could answer by scanning bookings for each query if q small? Not needed. But under 2s, sorting 200k okay. If q=1, sorting 200k maybe 0.1s, okay. Could optimize by if len(queries) * len(bookings) small? Not necessary.

Now, hidden tests may measure both functions separately with max inputs. Our functions allocate and sort. Good.

Now, one subtle performance issue: In count_active, if `queries` is a list, `if not queries` is O(1). `len(queries)` O(1). Good.

Now, if `bookings` is very large and all zero-length, count_active still loops over all bookings to filter. Could we detect no positive faster? Need loop anyway. max_overlap same.

Now, maybe use `for s, e in bookings:` where bookings is list of tuples; unpacking overhead. Fine.

Now, let's think about if times can be floats? Type int. If floats, bisect and sort work, but half-open? not.

Now, final answer code block only. Ensure no analysis outside. Done.