Write a Python module that will be saved as `solution.py`.

Implement `class LRUCache` with this interface:

```python
class LRUCache:
    def __init__(self, capacity: int, ttl: float | None = None, clock=time.monotonic, on_evict=None): ...
    def get(self, key, default=None): ...
    def put(self, key, value) -> None: ...
    def delete(self, key) -> bool: ...
    def __len__(self) -> int: ...
    def __contains__(self, key) -> bool: ...
```

Rules:
- `capacity < 1` raises `ValueError`.
- `clock` is a zero-argument callable returning the current time in seconds. Always use it, never call `time` functions directly.
- With a `ttl`, an entry expires once `clock() - time_it_was_last_put >= ttl`. An expired entry behaves as if it is absent everywhere (`get`, `__contains__`, `__len__`, `delete` returns `False`). With `ttl=None`, entries never expire.
- `get` returns the value and marks the key as most recently used. For a missing or expired key it returns `default` (and drops the expired entry).
- `put` inserts or updates. Updating an existing live key replaces the value, resets its expiry time and marks it most recently used.
- When `put` adds a new key to a full cache: first drop all expired entries; if the cache is still full, evict the least recently used entry.
- `on_evict(key, value)`, if given, is called **only** for entries evicted because of capacity. It is not called for expiry, `delete`, or overwrite.
- `__contains__` does not change recency.
- `delete(key)` removes a live key and returns `True`, otherwise returns `False`.
- With `ttl=None`, `get`, `put`, `delete` and `__contains__` must be O(1) on average.
