import json
import time


class Store:
    def __init__(self, clock=time.monotonic):
        self.clock = clock
        self._d = {}

    def _live(self, key):
        item = self._d.get(key)
        if item is None:
            return None
        if item[1] is not None and self.clock() >= item[1]:
            del self._d[key]
            return None
        return item

    def set(self, key, value, ttl=None):
        self._d[key] = (value, None if ttl is None else self.clock() + ttl)

    def get(self, key, default=None):
        item = self._live(key)
        return default if item is None else item[0]

    def delete(self, key):
        if self._live(key) is None:
            return False
        del self._d[key]
        return True

    def keys(self, prefix=""):
        return sorted(k for k in list(self._d) if k.startswith(prefix) and self._live(k) is not None)

    def dumps(self):
        now = self.clock()
        out = {}
        for k in self.keys():
            v, exp = self._d[k]
            out[k] = {"value": v, "ttl": None if exp is None else exp - now}
        return json.dumps(out)

    @classmethod
    def loads(cls, s, clock=time.monotonic):
        st = cls(clock=clock)
        for k, e in json.loads(s).items():
            st.set(k, e["value"], ttl=e["ttl"])
        return st
