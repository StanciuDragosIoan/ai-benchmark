import time
from collections import OrderedDict


class LRUCache:
    def __init__(self, capacity, ttl=None, clock=time.monotonic, on_evict=None):
        if capacity < 1:
            raise ValueError("capacity must be >= 1")
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock
        self.on_evict = on_evict
        self._d = OrderedDict()  # key -> (value, stamp)

    def _expired(self, stamp, now):
        return self.ttl is not None and now - stamp >= self.ttl

    def _live(self, key):
        item = self._d.get(key)
        if item is None:
            return None
        if self._expired(item[1], self.clock()):
            del self._d[key]
            return None
        return item

    def get(self, key, default=None):
        item = self._live(key)
        if item is None:
            return default
        self._d.move_to_end(key)
        return item[0]

    def put(self, key, value):
        now = self.clock()
        if self._live(key) is not None:
            self._d[key] = (value, now)
            self._d.move_to_end(key)
            return
        if len(self._d) >= self.capacity:
            if self.ttl is not None:
                for k in [k for k, (_, s) in self._d.items() if self._expired(s, now)]:
                    del self._d[k]
            if len(self._d) >= self.capacity:
                k, (v, _) = self._d.popitem(last=False)
                if self.on_evict:
                    self.on_evict(k, v)
        self._d[key] = (value, now)

    def delete(self, key):
        if self._live(key) is None:
            return False
        del self._d[key]
        return True

    def __contains__(self, key):
        item = self._d.get(key)
        return item is not None and not self._expired(item[1], self.clock())

    def __len__(self):
        now = self.clock()
        return sum(1 for _, s in self._d.values() if not self._expired(s, now))
