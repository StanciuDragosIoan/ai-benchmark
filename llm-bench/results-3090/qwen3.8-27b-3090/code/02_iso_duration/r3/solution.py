import re

def parse_duration(s: str) -> int:
    if not isinstance(s, str):
        raise ValueError(f"Invalid duration: {s!r}")

    pattern = r'^P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$'
    m = re.match(pattern, s)
    if not m:
        raise ValueError(f"Invalid duration: {s!r}")

    w, d, h, mi, sec = m.groups()

    # Reject bare "P" or "PT" (no actual components)
    if w is None and d is None and h is None and mi is None and sec is None:
        raise ValueError(f"Invalid duration: {s!r}")

    # Reject "T" with no time component (e.g. "P1DT")
    if 'T' in s and h is None and mi is None and sec is None:
        raise ValueError(f"Invalid duration: {s!r}")

    total = 0
    if w is not None:
        total += int(w) * 7 * 86400
    if d is not None:
        total += int(d) * 86400
    if h is not None:
        total += int(h) * 3600
    if mi is not None:
        total += int(mi) * 60
    if sec is not None:
        total += int(sec)

    return total
