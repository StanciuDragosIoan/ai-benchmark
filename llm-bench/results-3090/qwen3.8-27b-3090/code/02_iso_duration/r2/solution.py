import re

def parse_duration(s: str) -> int:
    pattern = r'^P(\d+W)?(\d+D)?(T(\d+H)?(\d+M)?(\d+S)?)?$'
    m = re.match(pattern, s)
    if not m:
        raise ValueError(f"Invalid ISO 8601 duration: {s!r}")

    # Reject bare 'P'
    if s == 'P':
        raise ValueError(f"Invalid ISO 8601 duration: {s!r}")

    # Reject 'T' with no time component (e.g. 'PT', 'P1DT')
    if m.group(3) is not None and m.group(4) is None and m.group(5) is None and m.group(6) is None:
        raise ValueError(f"Invalid ISO 8601 duration: {s!r}")

    weeks   = int(m.group(1)[:-1]) if m.group(1) else 0
    days    = int(m.group(2)[:-1]) if m.group(2) else 0
    hours   = int(m.group(4)[:-1]) if m.group(4) else 0
    minutes = int(m.group(5)[:-1]) if m.group(5) else 0
    seconds = int(m.group(6)[:-1]) if m.group(6) else 0

    return weeks * 604800 + days * 86400 + hours * 3600 + minutes * 60 + seconds
