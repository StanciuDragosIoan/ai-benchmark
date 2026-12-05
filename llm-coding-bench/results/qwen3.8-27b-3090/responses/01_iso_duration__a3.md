```python
import re


def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise ValueError("Input must be a string")

    if any(c.isspace() for c in s):
        raise ValueError("No whitespace allowed")

    negative = False
    if s.startswith('-'):
        negative = True
        s = s[1:]

    if not s.startswith('P'):
        raise ValueError("Duration must start with 'P'")

    s = s[1:]

    num = r'\d+(?:[.,]\d+)?'
    pattern = (
        rf'^({num}Y)?'
        rf'({num}M)?'
        rf'({num}W)?'
        rf'({num}D)?'
        rf'(T({num}H)?({num}M)?({num}S)?)?$'
    )

    m = re.match(pattern, s)
    if not m:
        raise ValueError(f"Invalid ISO 8601 duration: {s!r}")

    groups = m.groups()
    # groups[0]=Y, groups[1]=M(month), groups[2]=W, groups[3]=D,
    # groups[4]=T-part, groups[5]=H, groups[6]=M(minute), groups[7]=S

    # At least one component must be present
    component_indices = [0, 1, 2, 3, 5, 6, 7]
    present = [(i, groups[i]) for i in component_indices if groups[i] is not None]
    if not present:
        raise ValueError("At least one component is required")

    # If T is present, at least one time component must follow
    if groups[4] is not None:
        if groups[5] is None and groups[6] is None and groups[7] is None:
            raise ValueError("'T' must be followed by at least one time component")

    # Only the last component may have a decimal fraction
    last_pos = len(present) - 1
    for pos, (idx, val) in enumerate(present):
        if pos != last_pos and ('.' in val or ',' in val):
            raise ValueError("Only the last component may have a decimal fraction")

    def to_float(val: str) -> float:
        return float(val.replace(',', '.'))

    total = 0.0
    if groups[0] is not None:
        total += to_float(groups[0]) * 365 * 86400
    if groups[1] is not None:
        total += to_float(groups[1]) * 30 * 86400
    if groups[2] is not None:
        total += to_float(groups[2]) * 7 * 86400
    if groups[3] is not None:
        total += to_float(groups[3]) * 86400
    if groups[5] is not None:
        total += to_float(groups[5]) * 3600
    if groups[6] is not None:
        total += to_float(groups[6]) * 60
    if groups[7] is not None:
        total += to_float(groups[7])

    if negative:
        total = -total

    return total
```