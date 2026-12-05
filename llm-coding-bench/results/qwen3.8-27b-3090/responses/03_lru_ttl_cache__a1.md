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

    def _is_expired(self, timestamp: float) -> bool:
        if self._ttl is None:
            return False
        return self._clock() - timestamp >= self._ttl

    def _purge_expired(self) -> None:
        if self._ttl is None:
            return
        now = self._clock()
        to_remove = [k for k, (_, ts) in self._cache.items() if now - ts >= self._ttl]
        for k in to_remove:
            del self._cache[k]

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
        # New insertion (or replacing an expired entry)
        if len(self._cache) >= self._capacity:
            self._purge_expired()
            if len(self._cache) >= self._capacity:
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
        if self._ttl is not None:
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