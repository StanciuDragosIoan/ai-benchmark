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
        self._data: OrderedDict = OrderedDict()  # key -> (value, timestamp)

    def _is_expired(self, timestamp: float) -> bool:
        if self._ttl is None:
            return False
        return self._clock() - timestamp >= self._ttl

    def _make_room(self) -> None:
        # First, drop all expired entries (no on_evict for these)
        if self._ttl is not None:
            now = self._clock()
            expired = [k for k, (_, ts) in self._data.items() if now - ts >= self._ttl]
            for k in expired:
                del self._data[k]
        # If still full, evict the least recently used entry
        if len(self._data) >= self._capacity:
            key, (value, _) = self._data.popitem(last=False)
            if self._on_evict is not None:
                self._on_evict(key, value)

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
            _, timestamp = self._data[key]
            if not self._is_expired(timestamp):
                # Update existing live key
                self._data[key] = (value, now)
                self._data.move_to_end(key)
                return
            else:
                # Expired: remove and treat as new insertion
                del self._data[key]
        # New key insertion
        if len(self._data) >= self._capacity:
            self._make_room()
        self._data[key] = (value, now)
        self._data.move_to_end(key)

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
        return sum(1 for _, ts in self._data.values() if now - ts < self._ttl)

    def __contains__(self, key) -> bool:
        if key not in self._data:
            return False
        _, timestamp = self._data[key]
        return not self._is_expired(timestamp)
```