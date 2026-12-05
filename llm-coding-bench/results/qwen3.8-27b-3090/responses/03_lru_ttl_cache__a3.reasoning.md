Let me analyze the requirements carefully:

1. `LRUCache` class with `__init__(self, capacity, ttl=None, clock=time.monotonic, on_evict=None)`
2. Methods: `get`, `put`, `delete`, `__len__`, `__contains__`

Key rules:
- `capacity < 1` raises `ValueError`
- `clock` is a zero-arg callable, never call `time` directly
- TTL: entry expires when `clock() - time_it_was_last_put >= ttl`
- Expired entries behave as absent everywhere
- `get` returns value, marks as MRU. Missing/expired returns `default` and drops expired entry.
- `put` inserts or updates. Updating existing live key: replaces value, resets expiry, marks MRU.
- When `put` adds new key to full cache: first drop all expired entries; if still full, evict LRU.
- `on_evict(key, value)` called ONLY for capacity eviction. Not for expiry, delete, or overwrite.
- `__contains__` does NOT change recency.
- `delete(key)` removes live key, returns True. Otherwise False.
- With `ttl=None`, all operations must be O(1) average.

Design:
- Use a `dict` for O(1) lookup: `key -> (value, timestamp)`
- Use a `collections.OrderedDict` or a doubly-linked list for LRU ordering.

Actually, let me think about this more carefully. I need:
- O(1) get, put, delete, contains
- LRU ordering
- TTL tracking

I'll use a `collections.OrderedDict` which gives me O(1) move_to_end and popitem.

Structure:
- `self._data`: OrderedDict mapping `key -> (value, timestamp)`
- `self._capacity`: int
- `self._ttl`: float or None
- `self._clock`: callable
- `self._on_evict`: callable or None

For `get(key, default=None)`:
- If key not in `self._data`: return default
- If key in `self._data`:
  - Check if expired: `self._clock() - timestamp >= self._ttl`
  - If expired: delete the entry, return default
  - If not expired: move to end (MRU), return value

For `put(key, value)`:
- If key in `self._data`:
  - Check if expired
  - If expired: delete entry, then treat as new insertion
  - If not expired: update value, reset timestamp, move to end
- If key not in `self._data` (or was expired):
  - If len >= capacity:
    - First drop all expired entries
    - If still full: evict LRU (first item), call on_evict
  - Insert new entry with current timestamp

Wait, let me re-read: "When `put` adds a new key to a full cache: first drop all expired entries; if the cache is still full, evict the least recently used entry."

So the eviction logic is:
1. If adding a new key and cache is at capacity:
   a. Remove all expired entries
   b. If still at capacity, evict LRU entry (call on_evict)

For `delete(key)`:
- If key in `self._data`:
  - Check if expired
  - If expired: delete entry, return False
  - If not expired: delete entry, return True
- If key not in `self._data`: return False

For `__contains__(key)`:
- If key not in `self._data`: return False
- Check if expired
- If expired: delete entry, return False
- If not expired: return True (do NOT change recency)

For `__len__()`:
- Need to return count of non-expired entries
- But this should be O(1)... hmm, but with TTL we might need to check. Wait, the requirement says "With `ttl=None`, `get`, `put`, `delete` and `__contains__` must be O(1) on average." It doesn't say `__len__` must be O(1) with TTL. But with `ttl=None`, `__len__` should just be `len(self._data)`.

Actually wait, with TTL, `__len__` needs to account for expired entries. But the requirement only mandates O(1) for `ttl=None`. With TTL, we might need to iterate to find expired entries. But that's acceptable since the O(1) requirement is only for `ttl=None`.

Hmm, but actually let me re-read: "With `ttl=None`, `get`, `put`, `delete` and `__contains__` must be O(1) on average." It doesn't mention `__len__`. But with `ttl=None`, `__len__` is trivially O(1) since no entries expire.

With TTL, `__len__` would need to check for expired entries. I'll iterate and remove expired ones, then return the length. This is O(n) worst case but that's fine since the O(1) requirement is only for `ttl=None`.

Let me also think about the `on_evict` callback. It's called with `(key, value)` only for capacity eviction.

Let me code this up:

```python
import time
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int, ttl: float | None = None, clock=time.monotonic, on_evict=None):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._on_evict = on_evict
        self._data = OrderedDict()  # key -> (value, timestamp)
    
    def _is_expired(self, timestamp) -> bool:
        if self._ttl is None:
            return False
        return self._clock() - timestamp >= self._ttl
    
    def _purge_expired(self):
        if self._ttl is None:
            return
        now = self._clock()
        expired_keys = [k for k, (v, ts) in self._data.items() if now - ts >= self._ttl]
        for k in expired_keys:
            del self._data[k]
    
    def get(self, key, default=None):
        if key not in self._data:
            return default
        value, ts = self._data[key]
        if self._is_expired(ts):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value
    
    def put(self, key, value) -> None:
        if key in self._data:
            _, ts = self._data[key]
            if self._is_expired(ts):
                del self._data[key]
            else:
                self._data[key] = (value, self._clock())
                self._data.move_to_end(key)
                return
        # New key insertion (or key was expired)
        if len(self._data) >= self._capacity:
            self._purge_expired()
            if len(self._data) >= self._capacity:
                evict_key, (evict_value, _) = self._data.popitem(last=False)
                if self._on_evict is not None:
                    self._on_evict(evict_key, evict_value)
        self._data[key] = (value, self._clock())
    
    def delete(self, key) -> bool:
        if key not in self._data:
            return False
        _, ts = self._data[key]
        if self._is_expired(ts):
            del self._data[key]
            return False
        del self._data[key]
        return True
    
    def __len__(self) -> int:
        if self._ttl is not None:
            self._purge_expired()
        return len(self._data)
    
    def __contains__(self, key) -> bool:
        if key not in self._data:
            return False
        _, ts = self._data[key]
        if self._is_expired(ts):
            del self._data[key]
            return False
        return True
```

Wait, I need to double-check the `put` logic. When updating an existing live key, I should NOT call `on_evict`. That's correct in my code since I just update in place.

When adding a new key to a full cache:
1. Drop all expired entries
2. If still full, evict LRU and call on_evict

This looks correct.

Let me also verify: "Updating an existing live key replaces the value, resets its expiry time and marks it most recently used." - Yes, I set new timestamp and move_to_end.

One edge case: what if `put` is called with a key that exists but is expired? In that case, I delete it first, then treat it as a new insertion. This means if the cache is at capacity, I'll need to evict. Let me trace through:

- Cache has capacity 2, has keys A and B (both expired)
- `put(C, val)`:
  - C not in data, so go to new key path
  - len(data) = 2 >= capacity = 2
  - purge_expired: removes A and B, now len = 0
  - 0 < 2, no eviction
  - Insert C

That's correct.

Another edge case:
- Cache has capacity 2, has keys A (live) and B (expired)
- `put(C, val)`:
  - C not in data
  - len(data) = 2 >= capacity = 2
  - purge_expired: removes B, now len = 1
  - 1 < 2, no eviction
  - Insert C

Correct.

Another:
- Cache has capacity 2, has keys A (live) and B (live)
- `put(C, val)`:
  - C not in data
  - len(data) = 2 >= capacity = 2
  - purge_expired: nothing to remove, len still 2
  - 2 >= 2, evict LRU (A)
  - Call on_evict(A, val_A)
  - Insert C

Correct.

What about `put` updating an existing key when cache is at capacity?
- Cache has capacity 2, has keys A and B
- `put(A, new_val)`:
  - A is in data, not expired
  - Update A's value and timestamp, move to end
  - No eviction needed

Correct.

What about `put` with an expired key when cache is at capacity?
- Cache has capacity 2, has keys A (expired) and B (live)
- `put(A, new_val)`:
  - A is in data, but expired
  - Delete A
  - Now len = 1 < capacity = 2
  - Insert A with new value

Wait, in my code, after deleting the expired key, I fall through to the "new key insertion" path. Let me re-check:

```python
def put(self, key, value) -> None:
    if key in self._data:
        _, ts = self._data[key]
        if self._is_expired(ts):
            del self._data[key]
        else:
            self._data[key] = (value, self._clock())
            self._data.move_to_end(key)
            return
    # New key insertion (or key was expired)
    if len(self._data) >= self._capacity:
        ...
```

Yes, after deleting the expired key, it falls through to the new key insertion path. At that point, `len(self._data)` is 1 (just B), which is < capacity 2, so no eviction. Then insert A. Correct.

But what if:
- Cache has capacity 2, has keys A (expired) and B (live)
- `put(A, new_val)`:
  - A is in data, expired, delete A
  - len = 1 < 2, no eviction
  - Insert A

Correct.

What if:
- Cache has capacity 1, has key A (expired)
- `put(A, new_val)`:
  - A is in data, expired, delete A
  - len = 0 < 1, no eviction
  - Insert A

Correct.

What if:
- Cache has capacity 1, has key A (live)
- `put(B, new_val)`:
  - B not in data
  - len = 1 >= 1
  - purge_expired: nothing
  - len = 1 >= 1, evict A
  - on_evict(A, val_A)
  - Insert B

Correct.

I think the implementation is solid. Let me also make sure I'm not calling `time` functions directly - I'm using `self._clock()` everywhere. Good.

One more thing: the `clock` parameter defaults to `time.monotonic`. I need to import `time` at the top.

Let me finalize the code.