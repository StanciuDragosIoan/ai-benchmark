from collections import OrderedDict
import time


class TTLCache:
    def __init__(self, capacity: int, ttl: float, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self._capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._data: OrderedDict = OrderedDict()  # key -> (value, expiry)

    def _purge_expired(self) -> None:
        now = self._clock()
        expired = [k for k, (_, exp) in self._data.items() if now >= exp]
        for k in expired:
            del self._data[k]

    def put(self, key, value) -> None:
        if key in self._data:
            self._data[key] = (value, self._clock() + self._ttl)
            self._data.move_to_end(key)
        else:
            if len(self._data) >= self._capacity:
                self._purge_expired()
                if len(self._data) >= self._capacity:
                    self._data.popitem(last=False)
            self._data[key] = (value, self._clock() + self._ttl)

    def get(self, key, default=None):
        if key not in self._data:
            return default
        value, expiry = self._data[key]
        if self._clock() >= expiry:
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def __len__(self) -> int:
        now = self._clock()
        return sum(1 for (_, exp) in self._data.values() if now < exp)
