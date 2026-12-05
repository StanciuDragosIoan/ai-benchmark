import re

_NUM = r"(\d+(?:[.,]\d+)?)"
_RE = re.compile(
    rf"(-)?P(?:{_NUM}Y)?(?:{_NUM}M)?(?:{_NUM}W)?(?:{_NUM}D)?"
    rf"(T(?:{_NUM}H)?(?:{_NUM}M)?(?:{_NUM}S)?)?"
)
_FACTORS = [365 * 86400, 30 * 86400, 7 * 86400, 86400, 3600, 60, 1]


def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise ValueError("not a string")
    m = _RE.fullmatch(s)
    if not m:
        raise ValueError(f"invalid duration: {s!r}")
    groups = m.groups()
    neg, values, t_part = groups[0], groups[1:5] + groups[6:9], groups[5]
    present = [i for i, v in enumerate(values) if v is not None]
    if not present:
        raise ValueError("no components")
    if t_part is not None and all(values[i] is None for i in range(4, 7)):
        raise ValueError("T without time components")
    total = 0.0
    for i in present:
        v = values[i]
        if ("." in v or "," in v) and i != present[-1]:
            raise ValueError("fraction only allowed on last component")
        total += float(v.replace(",", ".")) * _FACTORS[i]
    return -total if neg else total
