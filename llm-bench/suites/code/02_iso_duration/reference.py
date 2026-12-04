import re

_RE = re.compile(r"^P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")


def parse_duration(s):
    if not isinstance(s, str):
        raise ValueError("not a string")
    m = _RE.match(s)
    if not m or not any(m.groups()):
        raise ValueError("invalid duration")
    if "T" in s and not any(m.group(i) for i in (3, 4, 5)):
        raise ValueError("T without time part")
    w, d, h, mi, sec = (int(g) if g else 0 for g in m.groups())
    return ((w * 7 + d) * 24 + h) * 3600 + mi * 60 + sec
