Let me analyze the requirements for the LRU Cache implementation:

1. **Class interface**: `LRUCache` with `__init__`, `get`, `put`, `delete`, `__len__`, `__contains__`

2. **`__init__` parameters**:
   - `capacity: int` - must be >= 1, else raise `ValueError`
   - `ttl: float | None = None` - time-to-live for entries
   - `clock: callable = time.monotonic` - zero-arg callable returning current time
   - `on_evict: callable | None = None` - called with `(key, value)` only for capacity evictions

3. **Key behaviors**:
   - LRU: most recently used is tracked, least recently used is evicted first
   - TTL: entries expire when `clock() - time_it_was_last_put >= ttl`
   - Expired entries behave as absent everywhere
   - `get`: returns value, marks as MRU. For missing/expired, returns default and drops expired entry
   - `put`: inserts or updates. Updating resets expiry and marks MRU. Adding new key to full cache: first drop expired, then evict LRU
   - `on_evict`: ONLY for capacity evictions, NOT for expiry, delete, or overwrite
   - `__contains__`: does NOT change recency
   - `delete`: removes live key, returns True/False
   - O(1) average for all operations when `ttl=None`

4. **Implementation approach**:
   - Use a `dict` for O(1) lookup: `key -> (value, timestamp, node)`
   - Use a doubly-linked list for O(1) LRU ordering
   - Or use `collections.OrderedDict` which gives O(1) move-to-end

Let me think about the structure:

- I'll use a dict mapping `key -> (value, timestamp)` and a doubly-linked list (or OrderedDict) for ordering.
- Actually, let me use a custom doubly-linked list with a dict for O(1) access.

Wait, let me reconsider. Using `OrderedDict` would be simpler:
- `OrderedDict` supports `move_to_end` for O(1) MRU marking
- First item is LRU, last item is MRU
- `__contains__` doesn't change order (good)
- But I need to store timestamps for TTL

Let me use a dict `self._data` mapping `key -> (value, timestamp)` and an `OrderedDict` or a custom linked list for ordering.

Actually, the simplest approach:
- `self._data: dict[key, tuple[value, float]]` - stores value and timestamp
- `self._order: OrderedDict` or a custom doubly-linked list for LRU ordering

Wait, I can just use a dict for data and a doubly-linked list for ordering. Or I can use `OrderedDict` where the keys are the cache keys, and store `(value, timestamp)` in the values.

Let me use:
- `self._cache: dict` mapping `key -> (value, timestamp)`
- `self._order: collections.OrderedDict` mapping `key -> None` (just for ordering)

Actually, even simpler: use `OrderedDict` as the single data structure:
- `self._cache: OrderedDict` mapping `key -> (value, timestamp)`
- `move_to_end(key)` for MRU
- First key is LRU

Let me think about the operations:

**`get(key, default=None)`**:
- If key not in cache: return default
- If key in cache:
  - Check if expired: `clock() - timestamp >= ttl`
  - If expired: remove from cache, return default
  - If not expired: `move_to_end(key)`, return value

**`put(key, value)`**:
- If key in cache:
  - Check if expired: if expired, remove it (treat as new insertion)
  - If not expired: update value, reset timestamp, `move_to_end(key)`
- If key not in cache (or was expired and removed):
  - If len(cache) >= capacity:
    - First, drop all expired entries
    - If still full, evict LRU (first item), call `on_evict`
  - Insert new entry with current timestamp

**`delete(key)`**:
- If key in cache:
  - Check if expired: if expired, remove, return False
  - If not expired: remove, return True
- If key not in cache: return False

**`__len__`**:
- Need to count only non-expired entries
- But this could be O(n) if we check all... 
- Wait, the requirement says "With `ttl=None`, `get`, `put`, `delete` and `__contains__` must be O(1) on average."
- It doesn't say `__len__` must be O(1) with TTL. But without TTL, it should be O(1).
- Without TTL: `len(self._cache)` is O(1)
- With TTL: we might need to check for expired entries. But we can lazily clean them.

Actually, for `__len__` with TTL, we need to count only live entries. We could:
- Iterate and count non-expired ones (O(n))
- Or maintain a count and decrement when we remove expired entries

But the problem says expired entries "behave as if they are absent everywhere" including `__len__`. So `__len__` must not count expired entries.

For O(1) without TTL: just return `len(self._cache)`.
With TTL: we need to check. But the O(1) requirement is only for `ttl=None`.

Let me think about `__len__` with TTL. We could:
- Iterate through all entries and count non-expired ones
- This is O(n) but that's acceptable since the O(1) requirement is only for `ttl=None`

Actually wait, let me re-read: "With `ttl=None`, `get`, `put`, `delete` and `__contains__` must be O(1) on average." - it doesn't mention `__len__` in the O(1) requirement. But `__len__` with `ttl=None` is trivially O(1) since no entries expire.

For `__len__` with TTL, I'll iterate and count non-expired entries. Or I could lazily purge expired entries.

Let me think about a cleaner approach for `__len__`:
- I'll purge expired entries lazily. When `__len__` is called, I'll iterate and remove expired ones, then return the length.
- Actually, iterating an OrderedDict and removing while iterating is tricky. Let me collect keys to remove first.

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
        self._cache: OrderedDict = OrderedDict()  # key -> (value, timestamp)
    
    def _is_expired(self, timestamp) -> bool:
        if self._ttl is None:
            return False
        return self._clock() - timestamp >= self._ttl
    
    def _purge_expired(self):
        if self._ttl is None:
            return
        now = self._clock()
        to_remove = []
        for key, (value, ts) in self._cache.items():
            if now - ts >= self._ttl:
                to_remove.append(key)
        for key in to_remove:
            del self._cache[key]
    
    def get(self, key, default=None):
        if key not in self._cache:
            return default
        value, ts = self._cache[key]
        if self._is_expired(ts):
            del self._cache[key]
            return default
        self._cache.move_to_end(key)
        return value
    
    def put(self, key, value) -> None:
        now = self._clock()
        if key in self._cache:
            _, ts = self._cache[key]
            if self._is_expired(ts):
                del self._cache[key]
            else:
                self._cache[key] = (value, now)
                self._cache.move_to_end(key)
                return
        # New insertion (or replacing expired)
        if len(self._cache) >= self._capacity:
            self._purge_expired()
            if len(self._cache) >= self._capacity:
                # Evict LRU (first item)
                lru_key, (lru_value, _) = self._cache.popitem(last=False)
                if self._on_evict is not None:
                    self._on_evict(lru_key, lru_value)
        self._cache[key] = (value, now)
    
    def delete(self, key) -> bool:
        if key not in self._cache:
            return False
        _, ts = self._cache[key]
        if self._is_expired(ts):
            del self._cache[key]
            return False
        del self._cache[key]
        return True
    
    def __len__(self) -> int:
        if self._ttl is None:
            return len(self._cache)
        self._purge_expired()
        return len(self._cache)
    
    def __contains__(self, key) -> bool:
        if key not in self._cache:
            return False
        _, ts = self._cache[key]
        if self._is_expired(ts):
            del self._cache[key]
            return False
        return True
```

Wait, let me re-check the `put` logic. When updating an existing live key:
- "Updating an existing live key replaces the value, resets its expiry time and marks it most recently used."
- So we update the value, set new timestamp, move to end. ✓

When adding a new key to a full cache:
- "first drop all expired entries; if the cache is still full, evict the least recently used entry"
- So: purge expired, then if still at capacity, evict LRU. ✓

`on_evict` is called only for capacity evictions. ✓ (I only call it in the eviction path)

Let me also check: "For a missing or expired key it returns `default` (and drops the expired entry)." - In `get`, if expired, I delete and return default. ✓

"An expired entry behaves as if it is absent everywhere (`get`, `__contains__`, `__len__`, `delete` returns `False`)." ✓

Let me also think about edge cases:
- What if `put` is called with a key that's already in the cache but expired? I treat it as a new insertion. I delete the expired entry first, then check capacity. This seems correct.

Wait, there's a subtle issue. If the key is in the cache but expired, and I delete it, then I need to check if the cache is at capacity. But since I just removed one entry, the cache is now at capacity-1, so I don't need to evict. Let me trace through:

1. Key is in cache, expired → delete it
2. Now `len(self._cache)` might be < capacity, so we skip eviction
3. Insert new entry

That's correct.

But what if the key is NOT in the cache, and the cache is full?
1. `len(self._cache) >= self._capacity` → True
2. Purge expired entries
3. If still full, evict LRU
4. Insert new entry

That's correct.

What if the key IS in the cache, is NOT expired, and we're updating?
1. Update value, reset timestamp, move to end
2. Return (no capacity check needed since we're not adding a new key)

That's correct.

One more thing: in `put`, when the key is in the cache but expired, I delete it and then fall through to the "new insertion" path. But I should make sure I don't double-check. Let me restructure:

```python
def put(self, key, value) -> None:
    now = self._clock()
    if key in self._cache:
        _, ts = self._cache[key]
        if self._is_expired(ts):
            del self._cache[key]
        else:
            self._cache[key] = (value, now)
            self._cache.move_to_end(key)
            return
    # New insertion (or replacing expired)
    if len(self._cache) >= self._capacity:
        self._purge_expired()
        if len(self._cache) >= self._capacity:
            lru_key, (lru_value, _) = self._cache.popitem(last=False)
            if self._on_evict is not None:
                self._on_evict(lru_key, lru_value)
    self._cache[key] = (value, now)
```

This looks correct.

Let me also think about whether `_purge_expired` could be expensive. It iterates through all entries. But this only happens when we're at capacity and adding a new key, so it's amortized fine.

Actually, I realize there might be an issue with `_purge_expired` when called from `put`. If I'm adding a new key and the cache is full, I purge expired entries. But what if the key I'm trying to add was just deleted (because it was expired)? Then the cache is no longer full. Let me trace:

1. Key "A" is in cache, expired
2. `put("A", new_value)`:
   - "A" is in cache, expired → delete "A"
   - Now cache has capacity-1 entries
   - `len(self._cache) >= self._capacity` → False (since we just removed one)
   - Insert "A" with new value
   - No eviction needed ✓

3. Key "B" is NOT in cache, cache is full
4. `put("B", value)`:
   - "B" not in cache
   - `len(self._cache) >= self._capacity` → True
   - Purge expired (might remove some)
   - If still full, evict LRU
   - Insert "B" ✓

Looks good.

One more consideration: the `__len__` method. With TTL, I call `_purge_expired()` which iterates all entries. This is O(n). Without TTL, it's O(1). The requirement only mandates O(1) for `ttl=None` case for specific methods, and `__len__` isn't even in that list. So this is fine.

Actually wait, re-reading: "With `ttl=None`, `get`, `put`, `delete` and `__contains__` must be O(1) on average." - `__len__` is not mentioned. But with `ttl=None`, `__len__` is trivially O(1) since `len(OrderedDict)` is O(1).

I think my implementation is correct. Let me finalize it.

Actually, I want to double-check one thing: the `__contains__` method should NOT change recency. In my implementation, I just check if the key is in the cache and if it's expired. I don't call `move_to_end`. ✓

And for `get`, I DO call `move_to_end`. ✓

Let me also make sure the type hint `float | None` works. In Python 3.10+, this syntax is valid. I'll use it as specified.

Let me write the final version.