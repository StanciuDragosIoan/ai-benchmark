import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity: int, ttl: float, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self._data: OrderedDict = OrderedDict()  # key -> (value, expiry)

    def _is_expired(self, expiry: float) -> bool:
        return self.clock() >= expiry

    def _purge_expired(self) -> None:
        expired = [k for k, (_, exp) in self._data.items() if self._is_expired(exp)]
        for k in expired:
            del self._data[k]

    def put(self, key, value) -> None:
        now = self.clock()
        expiry = now + self.ttl
        if key in self._data:
            self._data[key] = (value, expiry)
            self._data.move_to_end(key)
        else:
            if len(self._data) >= self.capacity:
                self._purge_expired()
                while len(self._data) >= self.capacity:
                    self._data.popitem(last=False)
            self._data[key] = (value, expiry)

    def get(self, key, default=None):
        if key not in self._data:
            return default
        value, expiry = self._data[key]
        if self._is_expired(expiry):
            del self._data[key]
            return default
        self._data.move_to_end(key)
        return value

    def __len__(self) -> int:
        now = self.clock()
        return sum(1 for _, exp in self._data.values() if now < exp)
