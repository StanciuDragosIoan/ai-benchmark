We need answer user's request: write Python module solution.py implementing LRUCache. Need output one Python code block containing complete file, nothing else. Need think thoroughly.

We need implement class with interface. Requirements:
- __init__(self, capacity: int, ttl: float | None = None, clock=time.monotonic, on_evict=None)
- capacity < 1 raises ValueError.
- clock zero-arg callable returning current time seconds. Always use it, never call time functions directly.
- ttl: entry expires once clock() - time_it_was_last_put >= ttl. Expired behaves absent everywhere (get, contains, len, delete False). With ttl=None never expire.
- get returns value and marks key MRU. Missing/expired returns default and drops expired entry.
- put inserts/updates. Updating existing live key replaces value, resets expiry time and marks MRU.
- When put adds new key to full cache: first drop all expired entries; if still full, evict LRU.
- on_evict called only for entries evicted because of capacity. Not called for expiry, delete, overwrite.
- contains does not change recency.
- delete removes live key returns True else False.
- With ttl=None, get, put, delete, contains O(1) average.

Need design. Use OrderedDict? Python's collections.OrderedDict supports move_to_end, popitem(last=False). But with TTL, need store timestamps. For O(1) average with ttl? The requirement only says with ttl=None O(1). With ttl, can be O(number expired) maybe? But we can do O(1) average if check head expiration lazily? Need careful: when ttl, expired entries can be anywhere? Since expiration based on last put, and LRU order is by last put/get? Wait recency: get marks MRU, put updates MRU. Expiry based on time_it_was_last_put, not last access. Important: get does NOT reset expiry. So an entry can be recently used (MRU) but expired if ttl elapsed since last put. Thus expired entries can be at MRU end, not only LRU. If we only check LRU when full, expired MRU entries remain and len includes? Requirement expired behaves absent everywhere including __len__. So __len__ must not count expired. If expired can be anywhere, maintaining len O(1) with ttl is tricky if not scanning. But requirement only O(1) for ttl=None. For ttl, maybe can scan? But __len__ should be O(?) not specified. Could implement with heap for expiry? Need ensure expired absent everywhere. Need decide acceptable.

We need implement robustly. Let's analyze semantics.

Data: key -> (value, put_time). Recency order: most recent use (get or put) at end. Expiry: based on put_time. get does not update put_time. So an entry can expire while at MRU. If get on expired, drop. contains on expired? Should it drop? It says expired behaves absent everywhere; get drops expired entry. Does contains drop? It says __contains__ does not change recency. It doesn't explicitly say drops expired. But if expired behaves absent, maybe should drop? It says get returns default (and drops expired entry). For contains, if expired, should return False. Could leave expired? But then len? If len must exclude expired, need know. If contains doesn't drop, len might need scan or maintain. Could drop expired in contains too? It says does not change recency, but dropping expired doesn't change recency of live entries. Is it allowed? Probably okay? But if contains on expired key, dropping it seems consistent. But if contains on live key, no recency change. If contains on expired, can drop. But if expired entries elsewhere, contains only checks one key.

Need __len__ exclude expired. With ttl, if expired can be anywhere, to compute len exactly may require scanning all entries or maintaining count of live. Could maintain live count by checking expiration when operations occur? But if no operations, len called after time passes: need know how many expired. Could use min-heap of (put_time, key) to know expired count? But entries can be updated (put_time changes), deleted, evicted. Need lazy heap. Then len can pop expired from heap and remove from dict? But if expired entry is in dict, to exclude from len we need remove it or count. We can maintain size = number of live entries. When time passes, some entries may expire. We can lazily expire using heap: while heap top put_time <= now - ttl? Actually expires once now - put_time >= ttl => put_time <= now - ttl. Pop heap entries; if key still in dict and its put_time matches and expired, remove from dict and size--. This can make len O(number expired) amortized. But need also handle recency order. If we remove expired entries from dict, OrderedDict removes. Good. But if expired entry is MRU, heap will remove it. Need ensure heap entries for updated keys: push new (put_time, key); old heap entries stale. When popping, check if key in dict and dict[key].put_time == heap_time (or <=? exact). If not, ignore. This gives O(log n) per put and len maybe O(log n * expired). But requirement only ttl=None O(1); with ttl can be O(log n). Is that okay? It doesn't forbid. But maybe they expect O(1) average for ttl=None only. Using heap for ttl is fine. But if ttl=None, avoid heap for O(1). Could branch.

Alternative: Use OrderedDict and for ttl, in __len__ scan? O(n). Heap better.

But need be careful: on_evict only capacity. If we expire via heap in len/get/contains/put, do not call on_evict. If capacity eviction, call on_evict.

Need implement with clock always. For ttl=None, no expiry. For ttl not None, use heap.

Potential issue: get marks MRU but does not reset expiry. If using OrderedDict, move_to_end(key). Store put_time unchanged. If entry expired, get should drop and return default. Need check expiration for key. If ttl not None and now - put_time >= ttl: remove from dict and size-- (no on_evict). But if we also have heap, removal via get should maybe not need heap cleanup; stale heap later ignored. size--. Good.

put:
- if key in dict:
   - if live? If expired, treat absent? Rule: Updating an existing live key replaces value... If key expired, it behaves absent. So put should insert new, not update. Need check expiration first. If expired, remove (no on_evict), size--, then treat as new. If live, update value, put_time=now, move_to_end, push heap if ttl. No eviction.
- else new key:
   - if ttl: maybe expire_all() before checking full? Rule: When put adds a new key to a full cache: first drop all expired entries; if still full, evict LRU. So if size == capacity, call _expire_all() (or maybe always call _expire_all before insertion? If not full, no need but could to keep len accurate? But len can lazy. For put new, if full, expire all. If after expiring size < capacity, insert. If still full, evict LRU (capacity) with on_evict.
   - But what if size < capacity but there are expired entries? We can insert without expiring all. But then size? If size counts live only, and there are expired entries still in dict? We need maintain size as live count. If we don't remove expired entries, size would be inaccurate if we count dict length. We can maintain size separately and only decrement when we discover expired. But if expired entries remain in dict, size should not count them. How to know? We can use heap to expire all before operations that need accurate size? For put new when not full, if there are expired entries not removed, size might be less than dict length. If size < capacity, insert and size++. But dict may contain expired entries, causing actual live count = size? We need ensure size equals number of live entries in dict. If we don't remove expired entries, size may be live count but dict includes dead. That's okay if we always check key liveness before treating as existing. But capacity full condition should be based on live count? Rule: cache full likely means number of live entries == capacity. Expired absent, so if size == capacity. If size < capacity, can insert even if dict has dead entries. But then dict length > capacity. Is that okay? It may accumulate dead entries until discovered. But __len__ should return live count; if we maintain size, okay. But memory could grow if no operations? But len can expire_all to clean. However if put new when size < capacity but dict has many dead, we insert, size++ maybe live count correct. But if later size reaches capacity, expire_all will clean. Need ensure when checking key in dict for update, if dead, we remove and size--? But size already didn't count it? Wait if size is live count, and dead entries remain in dict, size does not include them. When we discover a dead key, we should remove from dict but not decrement size (because it wasn't counted). But how know if it was counted? We need a flag or maintain size as dict length? Let's design.

Option A: size = len(dict) including dead? Then __len__ must subtract expired. Hard.

Option B: size = live count. Dead entries in dict are not counted. When we remove dead, do not change size. But when we insert new, size++. When we evict live, size--. When we delete live, size--. When we expire live (via heap or check), size-- and remove. Need ensure we don't double decrement if dead already removed from size. We can know by checking if entry is live at time of removal. If live, decrement; if already dead, no decrement. But if size is live count, and entry is dead, it is not counted. So remove no size change.

But how to determine live? now - put_time < ttl. If ttl not None. If live, size--. If dead, no.

However, if we use heap _expire_all, it will pop expired heap entries and if key in dict and put_time matches and is expired, remove and size--. But if we already removed dead via get, heap stale ignored. Good.

But if dead entries remain in dict and size doesn't count them, then when checking `if key in self._data` for put/get, we need check liveness. If dead, remove no size change. But if size didn't count it, okay. But how did it become dead without size decrement? It became dead due to time passing; we haven't decremented yet. So size currently still counts it? Ah important: size is live count at last operation. When time passes, an entry becomes expired, but if we don't update size, size still includes it until we discover/expire. So size is not accurate live count until we run expiration. Thus size = number of entries not yet known expired. It may overcount live count. __len__ must call _expire_all to make accurate. get on a specific key can check and if expired decrement. put full condition: if size == capacity? But size may overcount due to unknown expired. Rule says when put adds new key to full cache: first drop all expired entries; if still full evict. So before deciding full, if size == capacity (or maybe dict length? capacity) call _expire_all. If size < capacity but there are unknown expired, actual live < size < capacity, so not full; can insert. But size overcounts, so after insert size++ may exceed capacity? Example capacity 2, entries A,B live size=2. Time passes A expires unknown. size=2. put C: size==capacity -> expire_all removes A size=1, insert C size=2. Good. If size=1 (only B live, A dead unknown? But if A dead unknown, size would still be 2 because not discovered. So size cannot be 1 unless discovered. So size overcounts, never undercounts? It starts live count. When entries expire unknown, size remains old count. When discovered, decrement. So size >= actual live. It can be > capacity? No, we only insert when after expiration size < capacity, then size++ <= capacity. But if unknown expired, size may equal capacity while actual less. We expire before insert. If size < capacity, actual <= size < capacity, insert size++ <= capacity. So size never > capacity. Good.

But if dead entries remain in dict and size overcounts, `key in dict` for a dead key: size includes it until discovered. If get dead: check expired, remove, size--. Good. If put dead key: check expired, remove, size-- then insert as new size++ net same. Good. If delete dead: check expired, remove, size-- return False. Good. If contains dead: should return False. Should it decrement size? If we want size accurate, yes if we discover expired. But contains does not change recency; removing expired okay. But if contains dead and we decrement, fine. If contains live, no size change. But if contains doesn't call _expire_all, only checks key. If key dead, remove and size--. Good.

But __len__ must return accurate live count. It can call _expire_all() then return size. _expire_all uses heap to remove all expired entries. But if size overcounts due to expired entries not in heap? All puts push heap. Updates push new. So heap has entries. Need _expire_all pop while heap and heap[0].time <= now - ttl. For each, if key in data and data[key].put_time == t (or maybe <=? exact) and expired, remove and size--. But what about entries that expired but their heap entry was stale? The current put_time heap entry should be in heap. If we removed entry via get, stale ignored. If entry updated, old stale ignored, new in heap. Good.

But if ttl is very small and many expirations, _expire_all O(k log n). Fine.

Potential issue: using heap with float times and equality. If clock returns same time for multiple puts, heap entries (time, key). For stale check, need ensure we don't remove a live entry due to old heap entry with same time? Suppose put key at t=1, update key at t=1 (same clock). Old heap (1,key), new heap (1,key). data put_time=1. _expire_all at now=1+ttl: both heap entries expired. First pops, key in data put_time==1, remove size--. Second pops, key not in data ignore. Fine. Suppose put key at t=1, update at t=2. Old heap (1,key), new (2,key). At now=1.5 ttl=1? old expired, data put_time=2 not equal 1, ignore. Good. If clock non-monotonic? It says current time, assume monotonic. If same time and ttl=0? Expiry condition now - put_time >= ttl. If ttl=0, entry expires immediately? At put time now, now - put_time =0 >=0 true. But should a just put entry be expired? Rule: expires once clock() - time_it_was_last_put >= ttl. If ttl=0, yes immediately? But then put would insert then immediately expired? That seems odd. Usually ttl > 0. But ttl float could be 0. Need handle. If ttl=0, after put, get should return default? According to rule, yes if clock same, expired. But capacity eviction? If put new with ttl=0, entry expires immediately; should it occupy capacity? It behaves absent. But if we insert then _expire_all maybe remove. Need decide. Could allow ttl=0. But if ttl=0, every entry expires at put time. In put, after inserting, if we don't immediately expire, size includes it until next expiration. __len__ would expire_all and return 0. get would drop. But capacity: if capacity full, put new: first drop expired, if still full evict. If ttl=0, all existing expired, drop all, insert new, but new is also expired at same time. Should it be evicted? It is absent. But if we insert and size=1, len later 0. Is that okay? It might cause on_evict? No. But if subsequent put, existing new is expired, drop. Fine. However, if capacity=1, ttl=0, put A, put B: put A insert size=1. put B: size==capacity, expire_all: now - A.put_time >=0 true, remove A size=0, insert B size=1. No on_evict. Good. If get A immediately after put A: expired, drop. Good.

But _is_expired uses `now - put_time >= ttl`. If ttl=0 and now same, true. Good.

Need consider `clock` default time.monotonic. We must import time? The interface says clock=time.monotonic. In module, need `import time` to have default. But rule: Always use it, never call time functions directly. Importing time for default is okay? It says never call time functions directly. We can import time and use as default. Or use `from time import monotonic`? But default parameter evaluated at function definition. Need `import time` then `clock=time.monotonic`. That's calling? No. It's referencing. Should be okay. They likely mean don't call time.monotonic() inside methods except via clock. We can import time.

Need type hints? Use `float | None` requires Python 3.10. Could include `from __future__ import annotations`? Not necessary if 3.10. But to be safe, can use `Optional[float]`? User specified interface with `float | None`. We can use that. If environment <3.10, fails. But likely 3.10+. Could add `from __future__ import annotations` to allow 3.9? But `float | None` in annotation with future is okay? Yes. But default `clock=time.monotonic` still. We can include future import. But output complete file. Maybe no need.

Need choose data structures.

Simplest for ttl=None: OrderedDict mapping key -> value. size = len(orderdict). get: if key in od: move_to_end, return od[key]; else default. put: if key in od: od[key]=value; move_to_end; else: if len(od)==capacity: evict popitem(last=False), on_evict; od[key]=value. delete: if key in od: del od[key]; True else False. contains: key in od. len: len(od). O(1).

For ttl: Need store value and put_time. Could use OrderedDict mapping key -> [value, put_time] or small class. Need recency. Use OrderedDict. For expiry, heap list of (put_time, key). But if we use OrderedDict, removing arbitrary expired key via heap is O(1) average (dict pop). Good.

Could unify implementation for both ttl None and not. For ttl None, no heap, no times. But to keep code simple, can always store (value, put_time) and if ttl None ignore. But O(1) still okay. However, if ttl None, no need clock? But __init__ can call clock? No need. But maybe to satisfy always use clock? Only when ttl. For ttl None, entries never expire; no need clock. But could still store clock() on put? That calls clock, but not necessary. It might have side effects? clock should be zero-arg callable; calling it is okay. But if user passes fake clock, with ttl=None maybe tests expect not called? Not specified. Better not call clock if ttl is None? Rule always use it, never call time directly. It doesn't say must call when ttl None. But if ttl None, no expiry, no need. However, put updates? No expiry. Could avoid.

But unified with times may simplify. Need ensure O(1) average with ttl=None. OrderedDict operations O(1). Storing tuple okay. Heap not used.

Potential issue: on_evict called only for capacity eviction. If using unified, when ttl not None and put new full, we call _expire_all, then if size == capacity evict LRU. Need call on_evict with key, value. If on_evict is None, skip. If on_evict raises? Not specified. Let propagate.

Need define internal methods.

Let's design class:

import time
from collections import OrderedDict
import heapq

class LRUCache:
    def __init__(self, capacity: int, ttl: float | None = None, clock=time.monotonic, on_evict=None):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._on_evict = on_evict
        self._data = OrderedDict()  # key -> (value, put_time) maybe put_time None if ttl None
        self._size = 0  # number of entries not yet known expired? For ttl None exact.
        self._heap = [] if ttl is not None else None

But if ttl is not None, size may overcount until expiration. __len__ calls _expire_all. For ttl None, size exact.

Need maybe validate ttl? Not specified. If ttl negative? Expiry condition now - put_time >= negative always true, so entries expire immediately. Could allow. But maybe should raise? Not specified. Don't raise.

Internal _now(): return self._clock()

_is_expired(entry, now): if self._ttl is None: False; else now - entry[1] >= self._ttl

But if entry stored as [value, put_time]. Use list for mutability? We can store tuple and replace. For update, set new tuple.

_remove_key(key, now, decrement_size_if_live=True?) Need careful.

We need remove a key from data. It may be live or expired. We need adjust size only if it was counted (live at removal time? But if it has expired unknown, size still counts it until now. At removal time, if now - put_time >= ttl, it is expired. Should we decrement size? Yes, because size currently includes it if not previously removed. But if it was already known expired? We would have removed it already, so not in data. Thus any key in data at removal time is counted in size, regardless of whether it is currently expired? Wait if it expired unknown, size still includes it. If it is live, size includes it. So if key in data, size includes it. Therefore removing any key from data should decrement size by 1, except if we are removing a key that was already not counted? But we never leave dead entries without counting? Let's revisit. We considered size overcounts dead entries until discovered. That means dead entries are still counted in size. So size = number of entries in data (not live count) until expiration cleanup? Actually if we remove dead, size--. If we don't remove dead, size includes them. So size equals len(data) always? If we maintain size as len(data), then __len__ cannot just return size unless we expire_all. But we can maintain size = len(data) for internal capacity? But capacity should be live count? Rule: full cache likely live entries. If dead entries remain, len(data) may be capacity while live less. But put full condition says first drop expired if full. If we use size=len(data), when size==capacity, expire_all may reduce size. Good. If size<capacity, there may be dead entries but data length < capacity, insert. size remains len(data). Then __len__ must expire_all to return live count, which may be less than size. But if __len__ calls expire_all, it will remove dead and size becomes live count. That's okay. But if we don't call expire_all in operations, size may be len(data) including dead. For get on dead key, remove and size--. For put update dead key, remove size-- then insert size++. For delete dead, remove size-- return False. For contains dead, if we remove, size--. If contains live, no.

This may be simpler: size = len(data) (including not-yet-expired dead). But __len__ must return live count, so call _expire_all then return size. Capacity full condition: if size == capacity? But if size includes dead, and size == capacity, expire_all. If size < capacity, insert. But what if size > capacity? Should not happen if we always expire before insert when size==capacity. But if ttl=0 and we insert without immediate expiration, size can be capacity. Next put expire. Good. size never > capacity.

But if __len__ calls _expire_all, it removes dead and size becomes live. Then subsequent put with size<capacity may insert even if there are no dead. Good.

But if we use size = len(data), we don't need separate live count. But for __len__, after _expire_all, size is live count. For capacity, before insert, if size == capacity, _expire_all. But what if size < capacity but there are dead entries, and after inserting size may become capacity+? No, size is data length. If size < capacity, size+1 <= capacity. Good. Dead entries occupy data slots until cleaned, but capacity is on data length? Wait rule: cache capacity likely number of entries (live). Expired absent, so they should not count toward capacity. If dead entries remain in data, they are absent, so they should not count toward capacity. If size = data length including dead, then we might think cache is full when live count less, but we first drop expired if size==capacity. If size<capacity, we allow insert even though live count may be less. But dead entries still occupy data length, so data length can be capacity while live less. We clean when full. But if size<capacity, data length includes dead, so live count <= size < capacity. Inserting makes data length size+1 <= capacity. But live count after insert = live_before +1 <= size? Could live count exceed capacity? No, live_before <= size, so live_before+1 <= size+1 <= capacity. Good. So capacity of live entries not exceeded. But data length may include dead, up to capacity. That's okay.

However, if __len__ is not called, dead entries can remain and size=data length. If many puts of new keys while size<capacity? Since size includes dead, it may reach capacity sooner than live count, causing expiration cleanup. That's okay. But could it evict live entries unnecessarily? Example capacity 2, ttl large. Put A, B (size=2). A expires unknown. size=2. Put C: size==capacity, expire_all removes A size=1, insert C size=2. No evict. Good. If A expires but size=1? impossible if A in data. If A removed by get, size=1. Good.

What if dead entries not at LRU and size==capacity, expire_all removes them, maybe size<capacity, insert. Good.

Thus size can be len(data). But we need maintain it manually or just use len(self._data). Using len(OrderedDict) is O(1). We can avoid size variable. But for __len__ with ttl, need live count. Could call _expire_all then return len(self._data). For capacity, use len(self._data) == capacity. But if there are dead entries, len includes them. As above okay. But if len(data) < capacity but live count == capacity? impossible because live count <= len(data). Good.

But if we use len(data) for capacity, and __len__ returns live count after expiring, there is a discrepancy: internal len(data) may be > live count. But capacity rule says when put adds new key to a full cache: first drop all expired entries; if still full evict. Full should mean live count == capacity. If len(data) == capacity but live count < capacity, we drop expired and not evict. Good. If len(data) < capacity, live count < capacity, not full. So using len(data) as a conservative full check is okay? Suppose len(data) == capacity but live count == capacity? expire_all no change, evict. Suppose len(data) == capacity but live count < capacity, expire_all reduces, no evict. Suppose len(data) < capacity but live count == capacity? impossible. So yes.

But what if len(data) > capacity due to not cleaning? We must prevent. Insert only when len(data) < capacity or after expiring. If len(data)==capacity, expire, if still ==capacity evict one then insert. So len(data) never > capacity. Good.

Thus we can use `len(self._data)` as internal count of stored entries (live + stale expired not yet removed). But __len__ must return live count. For ttl None, live count = len(data). For ttl not None, __len__ calls _expire_all then len(data).

But get/contains/delete on expired key: Should they remove? get explicitly drops expired. delete returns False for expired; should it drop? It says expired behaves absent; delete otherwise False. It doesn't explicitly say delete drops expired, but likely okay to drop. contains? It says does not change recency. Dropping expired doesn't change recency of live. Could drop to keep data clean. But if contains on expired and we drop, size decreases. Is that allowed? It might affect capacity and on_evict? No on_evict. It might be observed by len. Since expired absent, len should not count it. Dropping in contains makes len accurate sooner. Should be fine. But if tests expect contains not to mutate? They only say does not change recency, not no mutation. But some might expect `__contains__` not to remove expired? The rule: expired entry behaves as if absent everywhere (`get`, `__contains__`, `__len__`, `delete` returns `False`). It doesn't say contains drops. But if it behaves absent, removing is okay? Could be side effect. To be safe, maybe `__contains__` should not drop expired? But then len? It can lazy. But if contains on expired returns False and leaves it, no recency change. Is leaving it a problem? Not if len uses expire_all. But if we use len(data) for capacity, leaving dead is okay. But if contains doesn't drop, dead entries may persist. That's okay. But if we want O(1) average with ttl=None, no issue. With ttl, heap cleanup. Which behavior is more expected? Usually `__contains__` should not have side effects except maybe lazy expiration? The spec explicitly says get drops expired. It doesn't say contains drops. It says __contains__ does not change recency. It might be safer to not drop in contains to avoid unexpected mutation. But if contains on expired key, and we don't drop, then later put same key: we need check expired and treat as new. That's fine. Later len will drop. But if we use heap _expire_all, it will drop. So contains can just check if key in data and not expired, without removing. But if it doesn't remove, size (len data) includes dead. That's okay. But if contains is called on a live key, no recency change. If called on expired, returns False. Should it call clock? Yes to check expiration. That's okay.

Delete: spec says delete removes a live key and returns True, otherwise False. For expired, otherwise False. Does it drop expired? Not specified. Could drop or not. If not, okay. But if delete on expired and we don't drop, no side effect. But if we use heap, stale. Fine. However, if delete on expired and we don't drop, then `len` later drops. Good. But if delete on expired and we do drop, also okay? It says removes a live key; for expired, it is absent, so no removal. Dropping an absent entry maybe side effect. To be conservative, only get drops expired explicitly. For delete/contains, maybe do not drop? But then internal data may contain expired entries. That's okay. But for put updating an existing expired key, we must treat as absent. If we don't drop in delete, put will check and drop (because it's an operation that may insert). That's fine.

But if we don't drop in contains/delete, size=len(data) includes dead. Capacity full check uses len(data). Suppose capacity 1, ttl small. Put A (data len 1). A expires. contains A returns False, data len 1. Put B: len==capacity, expire_all removes A, insert B. Good. Delete A returns False, data len 1. Put B same. Good.

But __len__ must call _expire_all, which will remove A and return 0. If after len, data clean.

What about get on expired: must drop. So get will remove and not call on_evict.

What about put on existing live key: update. If existing expired: treat as new. Need remove it before insertion? If we don't remove, and key in data, we might think update. So put must check expiration for existing key. If expired, remove (no on_evict) then proceed as new. This removal is necessary. It is like get dropping.

What about put new key when full: first drop all expired entries. This includes any expired existing keys. Use _expire_all.

Need implement _expire_all efficiently with heap. But if we don't drop in contains/delete, heap still needed for len and put full. Could also in _expire_all iterate over data? O(n). Heap better.

But if we use len(data) for capacity, and _expire_all removes expired entries, len(data) decreases. Need heap.

Potential issue: _expire_all with heap only removes entries whose put_time <= now - ttl. But if an entry was updated, old heap stale. Good. But if an entry is expired and its current heap entry is not at top because there are older stale entries? Heap top is min put_time. We pop until top not expired. If top is stale with put_time expired but key not in data or put_time mismatch, pop ignore. If top is live (put_time > threshold), then all later heap entries have put_time >= top > threshold, so no expired current entries. Good.

Need store put_time. For ttl None, can store None. For ttl not None, store float.

Could implement unified:

class LRUCache:
    def __init__(...):
       if capacity < 1: raise ValueError
       self._capacity = capacity
       self._ttl = ttl
       self._clock = clock
       self._on_evict = on_evict
       self._data = OrderedDict()
       self._heap = [] if ttl is not None else None

    def _now(self): return self._clock()

    def _is_expired(self, key, now=None):
        if self._ttl is None: return False
        if now is None: now = self._clock()
        value, put_time = self._data[key]
        return now - put_time >= self._ttl

But if key not in data, false.

    def _remove(self, key, now=None, drop_expired=False?)
Need different behaviors.

Maybe implement helper `_purge_expired_key(key, now)`:
- if key in data and ttl not None and now - put_time >= ttl:
    del data[key]
    return True
- return False

For get:
    if self._ttl is not None:
        now = self._clock()
        if key in self._data:
            value, put_time = self._data[key]
            if now - put_time >= self._ttl:
                del self._data[key]
                return default
    if key in self._data:
        self._data.move_to_end(key)
        value, _ = self._data[key]
        return value
    return default

But if ttl None, no clock call. If ttl not None, call clock once. If key not in data, no need? But to check expiration, need if key in data. Could call clock only if key in data and ttl not None. But if key not in data, no expiration. Good.

However, if key in data but expired, we delete. What about heap? Stale. No on_evict.

For contains:
    if key not in data: return False
    if ttl is not None:
        now = clock()
        value, put_time = data[key]
        if now - put_time >= ttl: return False  # do not delete? Could delete? Let's decide.
    return True

If we don't delete, okay. But if we don't delete, and later __len__ uses heap. Good. But if contains called on expired key many times, no cleanup. Fine.

But if contains doesn't delete, and then put same key: put will see key in data, check expired, delete, then insert. Good.

For delete:
    if key not in data: return False
    if ttl is not None:
        now = clock()
        value, put_time = data[key]
        if now - put_time >= ttl:
            # Should we delete? If we don't, return False. But then key remains. Is that okay? Yes.
            return False
    del data[key]
    return True

But if delete doesn't delete expired, then an expired key remains. `delete` returns False. If later `delete` again, still False. If later `len`, removed. Fine. But if capacity full and expired key remains, put will expire_all. Good.

But is it okay that delete on expired doesn't drop? Spec: expired behaves absent everywhere; delete returns False. It doesn't require drop. Good.

But there is a subtlety: If delete on expired doesn't drop, and then `put` same key when cache not full: put sees key in data, checks expired, deletes, then inserts. Good. If cache full, put new key (different) calls expire_all, which will drop expired. Good.

For put:
    now = self._clock() if ttl is not None else None? Need clock for new put_time if ttl not None. If ttl None, no need. But if updating live key with ttl None, no time.
    if key in data:
        if ttl is not None:
            value, put_time = data[key]
            if now - put_time >= ttl:
                del data[key]
                # treat as new; but now already obtained
            else:
                data[key] = (value, now)
                data.move_to_end(key)
                heapq.heappush(self._heap, (now, key))
                return
        else:
            data[key] = (value, None)
            data.move_to_end(key)
            return
    # new key (or expired removed)
    if len(data) == capacity:
        if ttl is not None:
            self._expire_all(now)  # use current now? But expire_all may call clock again? We can pass now to avoid extra.
        if len(data) == capacity:
            evict_key, (evict_value, _) = data.popitem(last=False)
            if self._on_evict is not None:
                self._on_evict(evict_key, evict_value)
    # insert
    if ttl is not None:
        data[key] = (value, now)
        heapq.heappush(self._heap, (now, key))
    else:
        data[key] = (value, None)

But careful: If key in data and expired, we delete it. Then len(data) may be capacity-1. We then insert. Good. But if key in data and expired, and len(data) was capacity, after delete len=capacity-1, no eviction. This matches treating expired absent. But rule for put adds a new key to full cache: first drop all expired entries. Here we only dropped this key, not all expired. If key expired and cache full, after dropping this key, len<capacity, so insert without dropping other expired. Is that okay? The rule says when put adds a new key to a full cache: first drop all expired entries; if still full evict. If we are putting an expired existing key, is it "adds a new key"? The key is absent, so yes adding a new key (same key but absent). The cache was full in terms of stored entries? If len(data)==capacity and includes this expired key. We drop this expired entry, len<capacity, insert. But there may be other expired entries. We didn't drop all. Does that violate? It says first drop all expired entries. If we don't drop all, but cache not full after dropping one, we insert. The final live count may be <= capacity. But expired entries remain. Is that a problem? It might affect recency? Expired entries absent, but remain in data. If we leave other expired entries, len(data) may be capacity after insert (because we removed one and added one). Live count maybe less. Future operations okay. But the rule explicitly says first drop all expired entries when put adds new key to full cache. Tests might check that expired entries are dropped (e.g., len after put? But len calls expire_all, so okay). They might check on_evict not called. They might check that if there are multiple expired entries, putting a new key when full drops all expired before possibly evicting. If we only drop the key being overwritten, and len becomes <capacity, we won't evict, but other expired remain. If later len, they drop. But if they test internal? They can't see internal except len/contains/get/delete. Since len will drop all, behavior same. But what about capacity eviction order? Suppose capacity 2, entries A (expired), B (live), C? Can't have 3. Need full with 2 stored: A expired, B live. Put C (new). Rule: drop all expired -> A removed, len=1, insert C, no evict. Our put C: key not in data, len==capacity (2), ttl not None -> _expire_all(now) removes A, len=1, insert C. Good. Suppose put A (expired existing) when full with A expired, B live. Rule: adding new key A to full cache: first drop all expired entries (A), len=1, insert A, no evict. Our put A: key in data expired, delete A, len=1, then new insert, no _expire_all. Same final. Other expired none. If there were A expired, B expired, capacity 2, put A: rule drop all expired (A,B), len=0, insert A. Our put A: delete A, len=1 (B expired remains), insert A, len=2. Final data has A live, B expired. len() will drop B and return 1. contains B false. get B false drops. Capacity? len(data)=2. If next put C: len==capacity, _expire_all removes B, insert C. No evict. Rule if after previous put had dropped B, data len=1, next put C len<capacity insert. Final same live entries. So okay.

But if on_evict? No capacity eviction in both. Good.

However, if put expired existing key when full and there are other expired entries, our data len after insert may be capacity, while rule would have len less. But observable len after put? __len__ calls expire_all, so returns live count. If no len, next put full will expire_all. So okay.

But there is a potential issue with LRU order and expired entries. Expired entries remain in OrderedDict and affect LRU eviction if not removed. But rule says when full, first drop all expired, then evict LRU among live. If we don't drop all expired in some path, and then evict, we might evict an expired entry? But we only evict after _expire_all when key not in data and len==capacity. For put expired existing key, we don't evict because len<capacity after deleting key. So no evict. For put new key, we call _expire_all before evict. Good. For put live update, no evict. So capacity eviction only after _expire_all. Thus evicted entry is live (not expired) because _expire_all removed all expired. Good.

But what if ttl is not None and we put new key when len(data) < capacity but there are expired entries, and we don't _expire_all. We insert. No eviction. Expired entries remain. LRU order includes expired entries. Later when full and put new, _expire_all removes them. Good.

Need ensure _expire_all removes all expired entries, including those that are MRU. Heap does.

But if we don't drop expired in contains/delete, heap still has entries. _expire_all will remove. Good.

Now, size/capacity using len(data). But __len__ with ttl calls _expire_all. Need implement _expire_all(now=None):
    if self._ttl is None: return
    if now is None: now = self._clock()
    threshold = now - self._ttl
    heap = self._heap
    data = self._data
    while heap and heap[0][0] <= threshold:
        put_time, key = heapq.heappop(heap)
        entry = data.get(key)
        if entry is not None and entry[1] == put_time:
            # It should be expired because put_time <= threshold
            del data[key]
    # What about ttl negative? threshold = now - negative = now + abs. heap top <= threshold may include live? If ttl negative, all entries expired. entry[1] == put_time, del. Good.
    # But if clock non-monotonic and now earlier than put_time? threshold maybe less. Fine.

But equality of floats: If put_time stored and heap has same object? We push `now` from clock. If clock returns float, equality okay. But if there are multiple puts with same time, equality works. If clock returns int, okay. If clock returns Decimal? float | None but could be any numeric. Equality okay. But if clock returns NaN? Not consider.

Potential issue: If an entry is updated at same time, old and new heap entries have same put_time and key. _expire_all threshold >= that time. It pops first, entry[1] == put_time, deletes. Pops second, entry None ignore. Good. If entry updated at later time, old put_time != entry[1], ignore. Good.

But what if an entry is deleted, then reinserted with same key at same put_time as old stale? Example: put A at t=1, delete A, put A at t=1 (clock same). Heap has (1,A) old, (1,A) new. data put_time=1. _expire_all at threshold >=1: pops first, entry[1]==1, deletes new entry erroneously? It can't distinguish old vs new if same time. This is a problem. If clock has zero resolution and delete/reinsert at same time, stale heap entry with same time can cause premature removal? But if threshold >=1, the new entry is also expired if ttl <=0? If ttl >0 and now=1, threshold=1-ttl <1, so not popped. If now later such that new entry expired, then deleting is correct. But what if old entry was deleted before expiry, reinserted at same time, and now threshold >=1 but new entry should be live? If threshold >=1 means now - 1 >= ttl. Since new put_time=1, it is also expired. So correct. If ttl negative, expired. If clock same and ttl=0, expired. So okay.

What if old entry evicted due capacity at t=1, reinserted at t=1, ttl large, now=1, threshold negative, not popped. Later now=2, ttl=1, threshold=1, new entry expired, correct. Old stale also expired. No issue.

What if old entry deleted at t=1, reinserted at t=2, old heap (1,A), new (2,A). At now=1.5, ttl=1, threshold=0.5, old not popped. At now=2.5, threshold=1.5, old popped, entry[1]=2 !=1 ignore. Good.

Thus equality okay.

But there is another issue: _expire_all only pops heap entries with put_time <= threshold. If an entry is expired but its heap entry was popped earlier as stale? Could that happen? Suppose key updated, old heap entry popped when threshold reached old time, ignored because entry[1] != old. New heap entry has later time, still in heap. Good. Suppose key deleted, old heap entry popped ignored. If reinserted with same key and same put_time? As above, if old popped before reinsert? Can't pop before threshold. If reinsert at same time, old and new indistinguishable. If old popped after reinsert, it may delete new if expired. If new not expired, threshold < time, old not popped. Good.

Need consider heap memory: stale entries accumulate. Could be O(number puts). Acceptable? Maybe. Could clean heap occasionally? Not required. But if many updates, heap grows. With ttl, O(log n) per put. Fine.

But requirement: With ttl=None, get, put, delete, contains O(1) average. Our unified with ttl None: no heap, no clock. OrderedDict operations O(1). Good.

Need think about `on_evict` called only for capacity eviction. In put, after _expire_all, if len(data)==capacity, popitem(last=False). But what if the LRU entry is expired but _expire_all failed to remove due to heap issue? Shouldn't. But to be safe, before evicting, we could check if evicted entry is expired and if so not call on_evict and maybe continue evicting? But rule says drop all expired first. If _expire_all is correct, no expired. But if ttl negative or clock weird? Could implement robust: while len(data)==capacity: evict LRU; if expired, remove without on_evict and continue; else call on_evict and break. But this could call on_evict for live. However, if _expire_all missed expired due to heap stale issue, this helps. But need ensure O(1) average ttl=None. For ttl not None, okay. But if we do while, could evict multiple expired. But _expire_all should have removed. Maybe not needed.

But there is a subtle case: _expire_all uses heap, but if an entry expires and its heap entry is not in heap because we didn't push? We push on every put/update. Good.

What about `put` updating existing live key: It resets expiry time. We push new heap. But we do not remove old heap. Good. It marks MRU. It does not call on_evict. Good.

What about `put` overwriting existing live key when cache full: no eviction. Good.

What about `put` adding new key to full cache with ttl=None: evict LRU, call on_evict. Good.

What about `put` adding new key to full cache with ttl not None, but some entries expired. _expire_all removes them. If still full, evict LRU. The LRU order after removing expired entries: OrderedDict retains order of remaining. The least recently used live entry is first. Good. But what if expired entries were before live entries; removing them doesn't change relative order. Good.

Need think about recency with get and expiry. get on live moves to end. Expiry based on put_time. If an entry is live but old put_time, get moves to MRU but does not reset expiry. It may expire soon. Heap has put_time old. _expire_all will remove it even though MRU. Good.

Now, potential issue with `__len__` calling `_expire_all` which may remove entries and thus change recency? Removing entries doesn't change relative recency of remaining. It may remove MRU expired. Fine. It does not call on_evict.

Potential issue with `__contains__` not dropping expired: If contains on expired key returns False, but does not drop. Then `__len__` later drops. Good. But if contains on expired key and then `put` same key when cache full: put sees key in data, checks expired, deletes, then inserts. It does not call _expire_all for other expired. As discussed okay. But if put same expired key when len(data)==capacity and there are other expired, final data len capacity. If then `__len__` returns live count. Good.

But could leaving expired entries in data cause `len(data) == capacity` and thus next put new key calls _expire_all, which may remove multiple expired, then insert. Good. No on_evict.

Now, should `__contains__` call clock? If ttl not None and key in data, yes. If key not in data, no. This is O(1). If clock has side effects, contains may call it. Is that expected? To determine expiration, yes. But spec says always use clock. For ttl None, no.

Should `delete` call clock for expired? Yes if key in data and ttl not None. If expired, return False. Should it drop? We choose not. But if we don't drop, and delete is called on expired key, it calls clock and returns False. If later len, drop. Good.

But if delete on expired key and we don't drop, then `delete` does not change data. Is that okay with "expired entry behaves as if it is absent everywhere"? It is absent for delete result, but still in internal. Observable no difference except maybe memory. Fine.

However, if delete on expired key doesn't drop, and then `put` a different new key when cache is full: _expire_all drops it. Good.

Now, what about `get` on expired key: must drop. Our get deletes. But if there are multiple expired, only that one. Good.

Potential issue: `get` on live key with ttl not None: We call clock, check not expired, move_to_end, return value. We do not push heap (put_time unchanged). Good.

Potential issue: `put` on live key with ttl not None: We call clock, update put_time, push heap. But if clock returns a time earlier than previous put_time (non-monotonic), expiry condition weird. Not consider.

Need maybe store value in separate dict? OrderedDict key -> (value, put_time). When value is unhashable? Key must be hashable for dict. Value can be anything. Tuple okay. If value is large, tuple overhead. Fine.

Could use `self._data[key] = (value, now)`. When updating, old tuple replaced.

Need ensure `on_evict` receives value, not tuple. We unpack.

Need consider `on_evict` may mutate cache? Not specified. If it calls get/put, could cause reentrancy. Not handle.

Need consider capacity type: `capacity < 1` raises ValueError. If capacity is float? `capacity < 1` works. But OrderedDict len compare. If capacity not int but e.g. 2.5, capacity <1 false. Should we require int? Interface says int. Could not validate. If capacity=2.5, len(data)==2.5 never true? Actually len int == float 2.5 false, so can exceed. But not required. Could cast? Better to treat as int? The spec says capacity: int. We can assume. But to be robust, maybe `if capacity < 1: raise ValueError`; `self._capacity = int(capacity)`? If capacity=2.5, int truncates to 2, maybe unexpected. If capacity=True (1), okay. If capacity='a', comparison raises TypeError. Fine. Don't cast.

Need maybe validate ttl? If ttl is not None and not numeric, operations may raise. Not specified.

Now, let's test mentally with scenarios.

Scenario ttl=None:
cap=2, on_evict record.
put a=1: data {a:(1,None)}
put b=2: {a,b}
get a: move end {b,a}, return1
put c=3: len==2, popitem last=False -> b, on_evict(b,2), insert c {a,c}
len=2, contains b False, delete a True, len1.
Good.

Scenario ttl=10, clock fake.
cap=2.
t=0 put a=1: data a put0, heap (0,a)
t=1 put b=2: data a,b
t=2 get a: now2, 2-0<10 live, move end {b,a}, return1
t=11 get a: now11, 11-0>=10 expired, delete a, return default. data {b}. heap stale.
len: _expire_all now11 threshold1: heap top (0,a) <=1, pop, data.get a None ignore. top (1,b) <=1? 1<=1 true, b expired? 11-1>=10 yes, delete b. len0. Good.

But wait b put at t=1, ttl=10, expires at t>=11. Yes.

Scenario get does not reset expiry:
t=0 put a, t=5 get a (live, move MRU), t=10 get a: 10-0>=10 expired. Good.

Scenario update resets expiry:
t=0 put a, t=5 put a (live, put_time=5, push), t=10 get a: 10-5<10 live. Good.

Scenario put new full with expired:
cap=2, ttl=10.
t=0 put a, t=1 put b. t=11 put c: key not in data, len=2, _expire_all now11 threshold1: heap (0,a) pop delete a, (1,b) pop delete b, len0, insert c. No on_evict. len1.
Good.

Scenario put new full with some live:
cap=2, ttl=10.
t=0 put a, t=1 put b. t=5 get a (move MRU, put_time0). t=11 put c: _expire_all threshold1: a put0 expired delete, b put1 expired? 11-1>=10 yes delete. Actually both expired. Need live: t=10 put b update? Let's set t=0 a, t=5 b, t=10 get a? a expires at 10 if ttl10 (>=). Need live b at t=11? b put5 expires15. a put0 expires10. t=11 put c: _expire_all threshold1: a delete, b put5 >1 live. len1, insert c. LRU order before: after t=10 get a, order b,a. Delete a -> b. Insert c -> b,c. No evict. Good.
If both live: t=0 a, t=5 b, t=11 put c with ttl20: _expire_all threshold -9 none, len2, evict LRU. Order after maybe b,a? If get a at t=10, order b,a, evict b. on_evict(b). Good.

Scenario on_evict not called for expiry/delete/overwrite:
- expiry via _expire_all no on_evict.
- get expired delete no on_evict.
- delete live no on_evict.
- put live update no on_evict.
Good.

Now, potential hidden tests: They may use a fake clock and expect `__len__` to not call clock? It must to expire. Fine.

They may expect `__contains__` to not call clock? But to know expired, must. Unless they expect contains to not expire? But spec says expired absent in contains. So must call clock if key present and ttl.

They may expect `__len__` to be O(1) average with ttl=None. Our len for ttl None returns len(data) no clock. Good.

They may expect `get`, `put`, `delete`, `__contains__` O(1) average with ttl=None. Our methods for ttl None: get checks key in data, move_to_end. put checks, maybe popitem. delete checks, del. contains checks. All O(1). Good.

They may test that `clock` is always used, never time directly. We import time for default. In methods, use self._clock. Good.

They may test default clock is time.monotonic. We set.

They may test `capacity < 1` raises ValueError. We do.

They may test `ttl` None entries never expire even if clock advances. We do.

They may test `ttl` expiration condition `>=`. We use >=.

They may test expired entry dropped by get. We do.

They may test expired entry absent in `__len__`. Our len calls _expire_all. But _expire_all uses heap. Need ensure it removes all expired, including those not in heap? All puts push. But what about initial? no.

Potential bug: If we don't drop expired in contains/delete, heap _expire_all will remove. But if an entry expires and then is updated? put checks expired and treats as new, pushes new. Old heap stale. Good.

Potential bug: If an entry expires, then `get` drops it. Heap stale. _expire_all later pops stale, data.get None ignore. Good.

Potential bug: If an entry expires, then `put` same key treats as new. It deletes old, pushes new. Old heap stale. Good.

Potential bug: If an entry expires, then `delete` (our choice) does not drop. Then `put` same key deletes old. Good.

Potential bug: If an entry expires, then `__contains__` returns False but doesn't drop. Then `__len__` drops. Good.

Potential bug: If an entry expires, then `put` a different key when len(data) < capacity. We don't _expire_all. The expired entry remains. len(data) maybe capacity? If len(data) < capacity, insert. Suppose capacity 3, data has A expired, B live (len2). Put C: len2<3, insert C len3. Live count 2. Data len3. Now put D: len3==capacity, _expire_all removes A len2, insert D len3. No evict. Good. If we had dropped A earlier, len2 insert C len2, put D len3 insert no evict. Same live. Good.

Potential bug: LRU order with expired entries not dropped can affect eviction if _expire_all fails to drop all before eviction. But _expire_all should. Let's prove _expire_all removes all expired entries in data.

Invariant: For every entry in data with put_time t, there is at least one heap entry (t, key) that has not been popped, unless the entry has been removed. When entry inserted/updated, push (t,key). When entry removed, heap entries may remain. _expire_all pops heap entries in increasing t. It stops when heap top t > threshold. For any expired entry in data, its current t <= threshold. Its heap entry (t,key) is in heap (not popped) because if it had been popped earlier, at that earlier time threshold' >= t? But if popped earlier, it would have been processed. Could it have been ignored due to entry[1] != t? If entry was updated after that heap entry was pushed, then current t is later, not this t. The current t has its own heap entry. If entry was removed and reinserted with same t? As discussed, if old heap entry popped after reinsert and t <= threshold, new entry also expired, so deleting is correct. But could old heap entry be popped and ignored because data.get(key) is None (entry removed), then later reinserted with same t, and old heap entry already gone, but new heap entry exists (pushed on reinsert). So current t has heap entry. Good. Thus _expire_all will pop current t and delete. So invariant holds.

But what if heap entry for current t was popped as stale because at that time data[key] had a different put_time, but later data[key] reverted to same t? Clock monotonic, put_time non-decreasing for a key? If clock can go backwards, maybe. Not consider. If same t after update? Could update at same time, old and new same t. If old popped when data put_time same, it would delete entry, not ignore. If entry was removed and reinserted same t, old popped before reinsert ignored, new heap exists. Good.

Thus _expire_all correct.

Now, one nuance: `__len__` with ttl not None calls `_expire_all()`, which calls `self._clock()`. If clock is expensive or has side effects, len calls it. Required.

Another nuance: `put` with ttl not None calls `self._clock()` at start. If key is live update, uses now. If key expired, uses now for new. If new, uses now. If cache full, _expire_all(now) uses same now. Good. But if _expire_all removes entries, and then we evict, all based on same now. Good. If on_evict callback calls clock or mutates? Not handle.

`get` with ttl not None calls clock only if key in data? In code, we can do:
```
def get(self, key, default=None):
    if self._ttl is not None:
        now = self._clock()
        entry = self._data.get(key)
        if entry is not None:
            if now - entry[1] >= self._ttl:
                del self._data[key]
                return default
    else:
        entry = self._data.get(key)
    if entry is not None:
        self._data.move_to_end(key)
        return entry[0]
    return default
```
But if key not in data and ttl not None, we call clock unnecessarily. Could avoid:
```
entry = self._data.get(key)
if entry is None: return default
if self._ttl is not None:
    now = self._clock()
    if now - entry[1] >= self._ttl:
        del self._data[key]
        return default
self._data.move_to_end(key)
return entry[0]
```
This calls clock only for present key. Good. But if key present and ttl None, no clock.

`__contains__`:
```
entry = self._data.get(key)
if entry is None: return False
if self._ttl is not None:
    now = self._clock()
    if now - entry[1] >= self._ttl:
        return False
return True
```
No delete.

`delete`:
```
entry = self._data.get(key)
if entry is None: return False
if self._ttl is not None:
    now = self._clock()
    if now - entry[1] >= self._ttl:
        return False
del self._data[key]
return True
```
No delete expired. But if we don't delete expired, and entry is expired, we return False. However, if ttl is not None and entry expired, but we don't delete, then `delete` does not drop. Is that okay? Yes. But maybe tests expect delete on expired to drop? They can't observe except len. If they do:
```
cache.put('a',1)
advance past ttl
assert cache.delete('a') is False
assert len(cache) == 0
```
Our len will drop and return 0. Good. If they do:
```
cache.put('a',1); advance; cache.delete('a'); cache.put('b',2); assert len(cache)==1
```
Our put b: if capacity? Suppose cap=1. data len1 (a expired). put b: key not in data, len==capacity, _expire_all removes a, insert b. len1. Good. If cap=2, data len1<2, insert b, data len2 (a expired,b live). len() returns 1. If they don't call len but contains a false. Good.

But if they do:
```
cache.put('a',1); advance; cache.delete('a'); assert 'a' not in cache
```
contains a: entry in data, clock, expired false. Good.

So not dropping in delete okay.

But there is a possible issue: If delete on expired doesn't drop, and then `put` same key when cache is full with other live entries, our put sees key in data expired, deletes it, then inserts. It does not call _expire_all for other expired. If len(data) was capacity, after delete len=capacity-1, insert len=capacity. No eviction. If there were other expired entries, they remain. Live count maybe capacity? Let's construct: cap=2, data A expired, B live. Put A (expired existing). Our: delete A len1, insert A len2. Live count 2? A live, B live. Good. No other expired. If data A expired, B expired, cap2. Put A: delete A len1 (B expired), insert A len2. Live count 1. Data len2. If next put C: len==cap, _expire_all removes B, insert C. Live count 2. Good. If rule had dropped B in put A, data len1, next put C len<cap insert. Same.

Now, what if `put` same expired key when data len < capacity but there are expired entries. It deletes key, inserts. No _expire_all. Fine.

Now, should `put` on expired existing key call `_expire_all` before insertion if len(data)==capacity? The rule says when put adds a new key to a full cache: first drop all expired entries. Our path for expired existing key does not call _expire_all, but it drops the key itself. If there are other expired, not all. But as argued observable same. However, could it affect on_evict in a scenario where after dropping only this key, len<capacity, so no eviction, but if we had dropped all expired, len even smaller, still no eviction. So no difference. If after dropping this key len==capacity? That would mean before delete len=capacity+1, impossible. So no eviction. Thus no on_evict difference.

Could it affect LRU order? Other expired entries remain, but no eviction now. Later eviction after _expire_all. Same.

Thus okay.

But to strictly follow rule, we could in put, after determining key is absent (including expired), if len(data) == capacity, call _expire_all. For expired existing key, after deleting it, len may be capacity-1, so no. If we want drop all expired even if not full? Rule only when full. Not needed.

Now, potential issue with using `len(self._data)` for capacity when `__len__` has expired entries. Suppose capacity=2, data len2 (A expired, B live). `len(cache)` calls _expire_all, removes A, data len1. Now put C: len1<2 insert, data len2. Good. If we didn't call len, put C: len2==cap, _expire_all removes A, insert. Good.

Now, need think about `on_evict` and expired entries in LRU position. Suppose cap=2, data A expired (LRU), B live. Put C. _expire_all removes A, len1, insert C. No on_evict. Good. If _expire_all didn't remove A (bug), popitem would evict A and call on_evict incorrectly. Our heap should remove. But to be extra safe, we could in eviction loop check expiration and not call on_evict for expired, and continue if expired. This would guard against heap missing. But if we do that, we need be careful with O(1) ttl=None. For ttl not None, okay. Could implement:
```
if len(self._data) == self._capacity:
    if self._ttl is not None:
        self._expire_all(now)
    if len(self._data) == self._capacity:
        evict_key, (evict_value, evict_time) = self._data.popitem(last=False)
        if self._ttl is not None and now - evict_time >= self._ttl:
            # should not happen; do not call on_evict, and maybe continue evicting expired
            # But we already popped one. Need while.
        else:
            if self._on_evict: self._on_evict(evict_key, evict_value)
```
If we use while, could evict multiple expired without on_evict until live. But if _expire_all correct, one live. This adds robustness. But if ttl not None and now - evict_time >= ttl for LRU, and we don't call on_evict, we should continue to evict next if still full. But if we popped an expired entry, len decreased. If still full, evict next. This could happen if _expire_all missed. But if we do this, we must ensure we don't call on_evict for expired. Good.

But if we use while, and all entries expired but _expire_all missed all, it will pop all without on_evict until len<capacity, then insert. Good.

However, if we use while and ttl is not None, but `now` is from before _expire_all. If clock advanced during on_evict? Not relevant. Use same now.

Could this while affect O(1) average with ttl=None? We can branch: if ttl is None, simple popitem and on_evict. If ttl not None, while. But not necessary. Simpler code maybe no while. But robust while might be good.

Need consider if `on_evict` is called for an entry that is expired at the moment of eviction due to clock advancing between _expire_all and popitem? We use same now, no. If clock is non-monotonic and _expire_all used now, popitem same now. Good.

Now, another design: Use `OrderedDict` with `move_to_end`. For ttl not None, `_expire_all` deletes arbitrary keys. OrderedDict deletion O(1). Good.

Potential issue: `OrderedDict` equality? Not relevant.

Potential issue: If key is unhashable, dict raises TypeError. Fine.

Potential issue: If `default` is a sentinel? get returns default. Fine.

Potential issue: If `on_evict` is not callable but not None? Spec says if given. We can just call; if not callable raises. Could check `if self._on_evict is not None`. Good.

Potential issue: If `capacity` is 0, raise ValueError. If negative, raise.

Potential issue: If `ttl` is None, `self._heap = None`. In `_expire_all`, if ttl None return. In put, if ttl None no heap.

Now, let's think about exact code style. User wants one Python code block containing complete file, nothing else. So final should be:
```python
import time
import heapq
from collections import OrderedDict

class LRUCache:
    ...
```
No explanations.

Need maybe include `from __future__ import annotations`? If using `float | None`, Python 3.10. Could include to be safe in 3.9? Actually `from __future__ import annotations` makes annotations strings, so `float | None` is not evaluated? In Python 3.9, the syntax `float | None` in annotation is still parsed? PEP 604 syntax is allowed in 3.10 only? I think the parser in 3.9 does not accept `|` for types? It might be a syntax error? Actually `float | None` is a binary or expression, syntactically valid in any Python 3 (float and None are expressions), but at runtime it tries `float.__or__(None)`? With future annotations, it's not evaluated, so no TypeError. But syntax is valid because `|` is operator. So `from __future__ import annotations` would allow 3.9. But default parameter `clock=time.monotonic` still. Could include. But if environment 3.9, `float | None` in function signature with future is okay. But if no future, in 3.9 it evaluates `float | None` and raises TypeError? Actually `type.__or__` added in 3.10, so 3.9 raises. To maximize compatibility, include `from __future__ import annotations`. But user likely uses 3.10. Including future is harmless. However, if they inspect annotations? Not. Could include.

But if we include `from __future__ import annotations`, must be first statement before imports. Code block:
```
from __future__ import annotations

import time
import heapq
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int, ttl: float | None = None, clock=time.monotonic, on_evict=None):
        ...
```
This is fine. But some graders may not expect future? It's okay.

Need maybe avoid `heapq` import if ttl None? Import okay.

Now, let's refine implementation.

Option: Use a nested `_Entry`? Tuple is fine.

Pseudo:
```
from __future__ import annotations
import time
import heapq
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int, ttl: float | None = None, clock=time.monotonic, on_evict=None):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._on_evict = on_evict
        self._data = OrderedDict()
        self._heap = [] if ttl is not None else None

    def _is_expired(self, entry, now):
        return self._ttl is not None and now - entry[1] >= self._ttl

    def _expire_all(self, now=None):
        if self._ttl is None:
            return
        if now is None:
            now = self._clock()
        threshold = now - self._ttl
        heap = self._heap
        data = self._data
        while heap and heap[0][0] <= threshold:
            put_time, key = heapq.heappop(heap)
            entry = data.get(key)
            if entry is not None and entry[1] == put_time:
                del data[key]

    def get(self, key, default=None):
        entry = self._data.get(key)
        if entry is None:
            return default
        if self._ttl is not None:
            now = self._clock()
            if now - entry[1] >= self._ttl:
                del self._data[key]
                return default
        self._data.move_to_end(key)
        return entry[0]

    def put(self, key, value) -> None:
        if self._ttl is not None:
            now = self._clock()
            entry = self._data.get(key)
            if entry is not None:
                if now - entry[1] < self._ttl:
                    self._data[key] = (value, now)
                    self._data.move_to_end(key)
                    heapq.heappush(self._heap, (now, key))
                    return
                else:
                    del self._data[key]
            if len(self._data) == self._capacity:
                self._expire_all(now)
            if len(self._data) == self._capacity:
                # evict LRU, with safety loop for any expired entries
                while len(self._data) == self._capacity:
                    evict_key, (evict_value, evict_time) = self._data.popitem(last=False)
                    if now - evict_time >= self._ttl:
                        continue
                    if self._on_evict is not None:
                        self._on_evict(evict_key, evict_value)
                    break
            self._data[key] = (value, now)
            heapq.heappush(self._heap, (now, key))
        else:
            if key in self._data:
                self._data[key] = (value, None)
                self._data.move_to_end(key)
                return
            if len(self._data) == self._capacity:
                evict_key, (evict_value, _) = self._data.popitem(last=False)
                if self._on_evict is not None:
                    self._on_evict(evict_key, evict_value)
            self._data[key] = (value, None)

    def delete(self, key) -> bool:
        entry = self._data.get(key)
        if entry is None:
            return False
        if self._ttl is not None:
            now = self._clock()
            if now - entry[1] >= self._ttl:
                return False
        del self._data[key]
        return True

    def __len__(self) -> int:
        if self._ttl is not None:
            self._expire_all()
        return len(self._data)

    def __contains__(self, key) -> bool:
        entry = self._data.get(key)
        if entry is None:
            return False
        if self._ttl is not None:
            now = self._clock()
            if now - entry[1] >= self._ttl:
                return False
        return True
```

Need examine put ttl branch with safety while. Suppose len(data)==capacity after _expire_all. We enter while. We pop LRU. If it is expired (shouldn't), continue. But if we continue, we do not call on_evict. If we pop live, call on_evict and break. But what if on_evict is None, break. Good. But what if all entries expired and while pops all until len<capacity, then loop ends, insert. No on_evict. Good.

But there is a bug: In while, if we pop an expired entry and continue, we do not push anything. Fine. But if we pop a live entry and call on_evict, then break. But what if on_evict callback modifies cache and changes len? Not handle.

But the while condition `while len(self._data) == self._capacity:` after popping expired could become < capacity, loop ends. Good.

However, if `self._ttl` is not None and `now - evict_time >= self._ttl` for a live? That's expired. Good.

But if `self._ttl` is negative, all entries expired. _expire_all should remove all. If not, while pops all without on_evict. Good.

But there is a subtle bug: In put ttl branch, if key in data and expired, we `del self._data[key]`. Then if len(data) == capacity, call _expire_all. But if len(data) was capacity+1? impossible. If len(data) after delete == capacity, that means before delete capacity+1, impossible. So if key expired and was in data, after delete len <= capacity-1, so no eviction. Good.

But what if key in data and live, we update and return. Good.

What if key not in data, len(data) == capacity, _expire_all removes some, len still capacity, while evicts live. Good.

What if key not in data, len(data) < capacity, but there are expired entries. We do not _expire_all. Insert. Data len may become capacity. Good.

Now, consider `put` ttl branch when key in data and expired, we delete it. But we do not clean heap. Fine. But we also do not call `_expire_all` even if len(data) == capacity after delete? As said impossible if before len <= capacity. But wait, could len(data) be > capacity due to previous bug? No.

Now, consider `put` ttl branch when key in data and live, but len(data) could be > capacity? No.

Now, consider `__len__` calls `_expire_all()` with now=None, which calls clock. `_expire_all` uses threshold = now - ttl. If ttl is None, return. Good.

Potential issue: `_expire_all` uses `entry[1] == put_time`. If put_time is a float and heap stores same value, okay. But if clock returns a custom object with equality weird? Not consider.

Potential issue: If `ttl` is `float('inf')`, threshold = now - inf = -inf. heap top <= -inf false unless put_time -inf. Entries never expire. Good. If `ttl` is `float('nan')`, comparison false? now - nan >= nan false. Entries never expire? Not specified.

Potential issue: If `clock` returns integer and ttl float, okay.

Now, let's think about whether `__contains__` should drop expired to maintain `len(data)`? We choose not. But then `len(data)` may include expired. `__len__` cleans. However, `put` uses `len(self._data) == self._capacity` to decide full. If `__contains__` doesn't drop, len(data) may be capacity due to expired, causing _expire_all. Good. If `__contains__` did drop, len(data) smaller, maybe no _expire_all. Both okay. Not dropping means contains has no side effect, which is safer.

But `delete` not dropping expired means delete has no side effect for expired. Spec says delete removes a live key; for expired, absent. So no side effect. Good.

`get` must drop expired. Our get does.

Now, one nuance: The rule says "With a ttl, an entry expires once clock() - time_it_was_last_put >= ttl. An expired entry behaves as if it is absent everywhere (get, __contains__, __len__, delete returns False). With ttl=None, entries never expire." It says get returns default (and drops the expired entry). It doesn't say get drops expired if key missing. Fine.

It says "put inserts or updates. Updating an existing live key replaces the value, resets its expiry time and marks it most recently used." If key expired, it's not existing live, so insert. Our put does.

"When put adds a new key to a full cache: first drop all expired entries; if the cache is still full, evict the least recently used entry." Our put for new key (not in data) does if len(data)==capacity. But what if len(data)<capacity but live count==capacity? impossible. What if len(data)==capacity but some expired, we drop all. Good.

But what if key is in data but expired, and len(data)==capacity. Is this "put adds a new key"? The key is absent, but it's the same key. It adds a new entry. Our put deletes the expired entry, then len<capacity, so doesn't drop all expired. But as argued observable. If we want strict, we could treat it as new and call _expire_all if len(data) == capacity before deletion? Let's design strict path:
```
entry = data.get(key)
if entry is not None and live:
   update return
# key absent (not in data or expired)
if entry is not None: del data[key]
if len(data) == capacity:
   _expire_all(now)
if len(data) == capacity: evict...
insert
```
This is what we have, except we delete before checking len. If len before deletion == capacity, after deletion len=capacity-1, so we won't _expire_all. To strictly drop all expired, we could check full before deleting expired? But if key expired and in data, and len==capacity, the cache is full (stored entries). Rule says first drop all expired entries. That includes this key and others. We could call _expire_all before deleting? But _expire_all would delete this key and others. Then insert. That might be simpler and strict. For put:
```
if ttl not None:
  now = clock()
  entry = data.get(key)
  if entry is not None and now - entry[1] < ttl:
      update return
  # absent or expired
  if len(data) == capacity:
      self._expire_all(now)
  # after expire_all, key may have been removed if expired
  if key in data: # could be live? If it was live we returned. If it was expired, expire_all removed. If not in data, no.
      # But what if key was expired and len(data) < capacity, expire_all not called, key still in data. Need remove.
      del data[key]
  if len(data) == capacity: evict...
  insert
```
But if len(data) < capacity and key expired, we need delete it before insert to avoid duplicate? We can just `if key in data: del data[key]` after expire_all. But if key was live, we returned. If key expired and len<capacity, delete. If key expired and len==capacity, expire_all likely deletes it (and others), then key not in data. If expire_all somehow doesn't (heap issue), delete. This strict path calls _expire_all whenever len(data)==capacity before insertion, even if key expired. That may drop all expired. It also may call _expire_all when putting an expired key and cache full, as rule. Good.

But need be careful: If key is live and len(data)==capacity, we update and return, no eviction. Good.

If key is expired and len(data)==capacity, we call _expire_all. It may remove key and others. Then if len still capacity, evict live. Then insert. This matches rule. It may call _expire_all even if after removing key len<capacity, but that's okay (drop all expired). It may remove other expired entries, which is required. It does not call on_evict. Good.

If key is expired and len(data)<capacity, we don't call _expire_all (not full), just delete key and insert. Other expired remain. Rule only requires drop all when full. Good.

This strict path might be better. Let's adapt.

Pseudo put ttl:
```
now = self._clock()
entry = self._data.get(key)
if entry is not None and now - entry[1] < self._ttl:
    self._data[key] = (value, now)
    self._data.move_to_end(key)
    heapq.heappush(self._heap, (now, key))
    return

# key is absent or expired
if len(self._data) == self._capacity:
    self._expire_all(now)

# If the key is still present, it must be expired (or _expire_all missed it); remove it.
if key in self._data:
    # It could be live? If it was live we would have returned. But what if _expire_all changed clock? no.
    # However, if key was not in data originally, it can't be present. If it was expired, remove.
    del self._data[key]

if len(self._data) == self._capacity:
    # evict LRU live
    evict_key, (evict_value, evict_time) = self._data.popitem(last=False)
    # safety: if expired, maybe loop
    if self._on_evict is not None and now - evict_time < self._ttl:
         self._on_evict(evict_key, evict_value)
    # if expired, no on_evict. But if expired, should we continue evicting? _expire_all should have removed. Could while.
```
But if we use while safety, need handle.

However, there is a subtle bug: If key was live, we returned. If key was expired and len(data)==capacity, _expire_all removes all expired, including key. Then `if key in self._data` false. Good. If key was expired and len(data)<capacity, _expire_all not called, key in data true, delete. Good.

But what if key was not in data, len(data)==capacity, _expire_all removes some expired, len still capacity, evict. Good.

What if key was not in data, len(data)<capacity, but there are expired entries. We insert without dropping. Good.

Now, if we use strict path, `put` on expired key when full will drop all expired, possibly making len<capacity, no eviction. Good.

Need adjust safety while. If after _expire_all len==capacity, we evict. We can do:
```
while len(self._data) == self._capacity:
    evict_key, (evict_value, evict_time) = self._data.popitem(last=False)
    if now - evict_time < self._ttl:
        if self._on_evict is not None:
            self._on_evict(evict_key, evict_value)
        break
    # else expired, do not call, continue
```
But if _expire_all correct, first is live. If not, loop may pop expired. Good.

But note: If `self._ttl` is not None, `now - evict_time < self._ttl` means live. If ttl negative, false for all, loop pops all. Good.

For ttl None branch, simple.

Could unify put for ttl None and not with a helper? Keep separate for clarity and O(1).

Now, consider `__len__` after strict put. If put expired key full, _expire_all drops all, len accurate. Good.

Now, consider `get` on expired key: It deletes only that key. Should it also drop all expired? No, only get drops expired entry (the one accessed). Good.

Now, consider `delete` on expired key: We return False and do not delete. But if we want strict "expired absent everywhere", maybe delete should drop? It says delete removes a live key and returns True, otherwise False. It doesn't say drops expired. I'd keep no side effect. But if delete on expired key and then `put` same key when full, strict put will call _expire_all if len==capacity, dropping it. If len<capacity, put will delete it. Good.

Now, consider `__contains__` on expired key: no delete. Good.

Now, one potential issue: Using `len(self._data) == self._capacity` in put ttl branch before `_expire_all`. If `__len__` was called earlier, it expired all, so len(data)=live count. If not, len(data) may include expired. If len(data) < capacity, we don't _expire_all. But what if live count == capacity and len(data) < capacity? impossible. What if live count == capacity and len(data) == capacity? _expire_all no change, evict. Good.

Now, what if len(data) > capacity due to a bug or because capacity changed? Capacity not change. No.

Now, think about heap and `_expire_all` when `ttl` is not None but `self._heap` is empty. It returns. But if data has entries and heap empty due to bug? No.

Now, consider memory of heap with many updates. Could grow unbounded even if entries evicted. In a long-running cache with ttl, heap may accumulate stale entries. Could be a problem. We can mitigate by occasionally cleaning heap? But not required. However, if many puts and evictions, heap size O(total puts), which could be large. Is that acceptable? The problem likely expects O(1) with ttl=None, but with ttl maybe O(log n) and memory O(n) not O(total puts). We should strive to keep heap O(n) live entries, not stale. Can we remove stale heap entries efficiently? Hard. But we can avoid heap and use a different structure? Let's explore.

Alternative for TTL: Since expiry based on last put, and recency based on last access. Need know all expired for len and put full. Could maintain a min-heap of expiry times. Stale entries issue. Could use a dict of key -> put_time and heap. Stale heap entries can be many. But typical solutions accept lazy heap. Memory O(number of puts). If tests do many puts, maybe memory issue? Could be. We can improve by using a heap of (put_time, key, version) and a version counter per key? Still stale. Could periodically rebuild heap when stale count high. Or use a sorted structure? Python no built-in. Could use `heapq` and clean when heap size > 2*len(data) + something. Rebuild heap from data items: `self._heap = [(put_time, key) for key, (_, put_time) in data.items()]; heapq.heapify(self._heap)`. This can be O(n) occasionally, amortized O(1) if threshold. But with ttl, O(1) not required. Could implement to bound memory.

But rebuilding heap while there are expired entries? We can rebuild from current data, including expired not