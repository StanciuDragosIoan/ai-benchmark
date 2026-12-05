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

    def _purge_expired(self) -> None:
        if self._ttl is None:
            return
        now = self._clock()
        expired = [k for k, (_, ts) in self._data.items() if now - ts >= self._ttl]
        for k in expired:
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
        # New key insertion (or key was expired and removed)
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