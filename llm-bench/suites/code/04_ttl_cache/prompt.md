Write a class `TTLCache(capacity: int, ttl: float, clock=time.monotonic)`.

- `put(key, value)` stores the value; it expires `ttl` seconds after this put (per the injected `clock()`).
- `get(key, default=None)` returns the value, or `default` if missing or expired (an expired entry is removed). A successful get marks the key most recently used but does NOT extend its expiry.
- When a put would exceed `capacity`, first drop expired entries, then evict the least recently used entry. Putting an existing key replaces its value, renews its expiry and marks it most recently used.
- `len(cache)` counts only non-expired entries.
- `capacity < 1` raises `ValueError`.
Only the standard library.
