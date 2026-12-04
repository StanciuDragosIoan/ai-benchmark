import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity")
        self.capacity, self.ttl, self.clock = capacity, ttl, clock
        self._d = OrderedDict()

    def _purge(self):
        now = self.clock()
        for k in [k for k, (_, exp) in self._d.items() if exp <= now]:
            del self._d[k]

    def put(self, key, value):
        self._d.pop(key, None)
        if len(self._d) >= self.capacity:
            self._purge()
        while len(self._d) >= self.capacity:
            self._d.popitem(last=False)
        self._d[key] = (value, self.clock() + self.ttl)

    def get(self, key, default=None):
        item = self._d.get(key)
        if item is None:
            return default
        if item[1] <= self.clock():
            del self._d[key]
            return default
        self._d.move_to_end(key)
        return item[0]

    def __len__(self):
        self._purge()
        return len(self._d)
