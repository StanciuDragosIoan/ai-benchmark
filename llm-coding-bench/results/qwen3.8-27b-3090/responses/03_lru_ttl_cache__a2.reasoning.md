Let me analyze the requirements carefully:

1. `LRUCache` class with capacity, ttl, clock, and on_evict parameters
2. `capacity < 1` raises `ValueError`
3. `clock` is a zero-arg callable - always use it, never call `time` directly
4. TTL: entry expires when `clock() - time_it_was_last_put >= ttl`. Expired entries behave as absent everywhere.
5. `get`: returns value, marks as MRU. Missing/expired returns default (and drops expired entry).
6. `put`: inserts or updates. Updating existing live key replaces value, resets expiry, marks MRU.
7. When `put` adds new key to full cache: first drop all expired entries; if still full, evict LRU.
8. `on_evict(key, value)` called ONLY for capacity evictions. Not for expiry, delete, or overwrite.
9. `__contains__` does not change recency.
10. `delete(key)` removes live key, returns True. Otherwise False.
11. With `ttl=None`, all operations must be O(1) average.

Design:
- Use a `collections.OrderedDict` for O(1) LRU operations (move_to_end, popitem(last=False))
- Store entries as `(value, timestamp)` where timestamp is when it was last put
- For TTL checking: compare `clock() - timestamp >= ttl`

Let me think about the implementation:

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
    
    def _is_expired(self, timestamp):
        if self._ttl is None:
            return False
        return self._clock() - timestamp >= self._ttl
    
    def get(self, key, default=None):
        if key not in self._data:
            return default
        value, timestamp = self._data[key]
        if self._is_expired(timestamp):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value
    
    def put(self, key, value) -> None:
        now = self._clock()
        if key in self._data:
            # Check if expired
            _, timestamp = self._data[key]
            if self._is_expired(timestamp):
                # Remove expired entry
                del self._data[key]
                # Now it's like adding a new key
                self._make_room()
                self._data[key] = (value, now)
                self._data.move_to_end(key)
            else:
                # Update existing
                self._data[key] = (value, now)
                self._data.move_to_end(key)
        else:
            # New key
            if len(self._data) >= self._capacity:
                self._make_room()
            self._data[key] = (value, now)
            self._data.move_to_end(key)
    
    def _make_room(self):
        # First drop all expired entries
        if self._ttl is not None:
            now = self._clock()
            expired_keys = [k for k, (v, ts) in self._data.items() if now - ts >= self._ttl]
            for k in expired_keys:
                del self._data[k]
        # If still full, evict LRU
        if len(self._data) >= self._capacity:
            key, (value, _) = self._data.popitem(last=False)
            if self._on_evict is not None:
                self._on_evict(key, value)
    
    def delete(self, key) -> bool:
        if key not in self._data:
            return False
        _, timestamp = self._data[key]
        if self._is_expired(timestamp):
            del self._data[key]
            return False
        del self._data[key]
        return True
    
    def __len__(self) -> int:
        if self._ttl is None:
            return len(self._data)
        now = self._clock()
        # Count non-expired entries
        count = 0
        for key, (value, ts) in self._data.items():
            if now - ts < self._ttl:
                count += 1
        return count
    
    def __contains__(self, key) -> bool:
        if key not in self._data:
            return False
        _, timestamp = self._data[key]
        return not self._is_expired(timestamp)
```

Wait, let me reconsider the `put` method. When updating an existing key that is expired, should I call `_make_room`? Let me re-read the rules:

"When `put` adds a new key to a full cache: first drop all expired entries; if the cache is still full, evict the least recently used entry."

So the "make room" logic only applies when adding a NEW key. If we're updating an existing key (even if expired), we just replace it. But wait - if the key is expired, it "behaves as if it is absent everywhere". So updating an expired key is like adding a new key? Let me think...

Actually, re-reading: "Updating an existing live key replaces the value, resets its expiry time and marks it most recently used." This implies that updating only applies to LIVE keys. If the key is expired, it's as if it's absent, so it would be treated as a new key insertion.

But wait - if the key is already in the dict (just expired), and we're "adding" it, do we need to make room? The key is already taking up a slot. Let me think about this more carefully.

If key is in `self._data` but expired:
- It behaves as absent
- So `put(key, value)` is like adding a new key
- But the key already occupies a slot in the OrderedDict
- If we just delete it and re-add, we don't need to make room because we're not increasing the size

Actually, I think the simplest approach is:
- If key is in data and not expired: update in place (replace value, reset timestamp, move to end)
- If key is in data but expired: delete it, then treat as new key insertion
- If key is not in data: treat as new key insertion

For new key insertion:
- If len >= capacity: make room (drop expired, then evict LRU)
- Insert new key

Wait, but if the key was in data (expired) and we delete it, then len might be < capacity, so we don't need to make room. That makes sense.

Let me also reconsider: when we "drop all expired entries" in `_make_room`, should we be careful about the key we're about to insert? No, because we only call `_make_room` when the key is NOT in the data (or we already removed it).

Actually wait - there's a subtle issue. In `_make_room`, we drop expired entries. But what if the key we're about to insert was already removed (because it was expired)? That's fine, we already handled that.

Let me also think about `__len__`. The spec says "an expired entry behaves as if it is absent everywhere (get, __contains__, __len__, delete returns False)". So `__len__` should only count non-expired entries. But it shouldn't modify the cache (no cleanup). Let me re-read... it just says it behaves as if absent for `__len__`. So we count only non-expired ones.

But wait - should `__len__` also clean up expired entries? The spec doesn't say it should. It just says expired entries are not counted. I'll just count without cleaning up.

Actually, let me reconsider the `put` with an expired existing key. The spec says:
- "put inserts or updates. Updating an existing live key replaces the value, resets its expiry time and marks it most recently used."
- "When put adds a new key to a full cache: first drop all expired entries; if the cache is still full, evict the least recently used entry."

So if the key exists but is expired, it's treated as a new key. But since the key already occupies a slot, after removing it, the cache has one fewer entry. So we don't need to make room (unless there are other expired entries that we should clean up first).

Hmm, actually let me think about this differently. The rule says "When put adds a new key to a full cache". If the key was expired and we remove it, the cache is no longer full (it has capacity-1 entries). So we just insert. No need to evict.

But what if there are OTHER expired entries? The rule says "first drop all expired entries". But this only applies when the cache is full. If after removing the expired key, the cache is not full, we don't need to drop other expired entries.

Let me restructure:

```python
def put(self, key, value) -> None:
    now = self._clock()
    if key in self._data:
        _, timestamp = self._data[key]
        if not self._is_expired(timestamp):
            # Update existing live key
            self._data[key] = (value, now)
            self._data.move_to_end(key)
            return
        else:
            # Key is expired, remove it
            del self._data[key]
    
    # New key insertion (or re-insertion of expired key)
    if len(self._data) >= self._capacity:
        self._make_room()
    self._data[key] = (value, now)
    self._data.move_to_end(key)
```

This looks correct. If the key was expired and we removed it, `len(self._data)` is now `capacity - 1` (assuming it was full), so we don't call `_make_room`.

But what if the cache was full with `capacity` entries, one of which is the expired key we just removed? Then `len` is `capacity - 1`, and we just insert. Good.

What if the cache was full with `capacity` entries, and the key we're inserting is NOT in the cache? Then `len` is `capacity`, and we call `_make_room`. Good.

What if the cache has `capacity` entries, the key IS in the cache but expired, and there are other expired entries? We remove the key (now `capacity - 1`), then since `len < capacity`, we don't call `_make_room`. We just insert. The other expired entries stay. That's fine - they'll be cleaned up when needed.

I think this is correct. Let me finalize the code.

One more thing: the `on_evict` callback. It's called ONLY for capacity evictions. Not for:
- Expiry (when we drop expired entries in `_make_room`)
- `delete`
- Overwrite (updating an existing key)

In my `_make_room`, I only call `on_evict` for the LRU eviction, not for the expired entries I drop. Good.

Let me also make sure I'm not calling `time` functions directly. I use `self._clock()` everywhere. The default is `time.monotonic` but I never call `time.monotonic()` directly in the class methods.

Let me write the final version.