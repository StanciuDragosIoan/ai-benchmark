```python
def parse_duration(s: str) -> float:
    if not isinstance(s, str) or not s:
        raise ValueError("Input must be a non-empty string")

    if any(c.isspace() for c in s):
        raise ValueError("No whitespace allowed")

    negative = False
    idx = 0

    if s[0] == '-':
        negative = True
        idx = 1

    if idx >= len(s) or s[idx] != 'P':
        raise ValueError("Must start with P")
    idx += 1

    date_order = ['Y', 'M', 'W', 'D']
    time_order = ['H', 'M', 'S']

    date_components = []
    time_components = []
    had_T = False

    # Parse date components
    expected_date_idx = 0
    while idx < len(s) and s[idx] != 'T':
        if not s[idx].isdigit():
            raise ValueError(f"Expected digit at position {idx}")

        num_str = ''
        while idx < len(s) and s[idx].isdigit():
            num_str += s[idx]
            idx += 1

        if idx < len(s) and s[idx] in ('.', ','):
            num_str += s[idx]
            idx += 1
            if idx >= len(s) or not s[idx].isdigit():
                raise ValueError("Expected digit after decimal separator")
            while idx < len(s) and s[idx].isdigit():
                num_str += s[idx]
                idx += 1

        if idx >= len(s):
            raise ValueError("Expected unit letter")

        unit = s[idx]
        if unit not in date_order:
            raise ValueError(f"Unexpected unit '{unit}' in date part")

        if date_order.index(unit) != expected_date_idx:
            raise ValueError(f"Units out of order: expected '{date_order[expected_date_idx]}', got '{unit}'")

        expected_date_idx += 1
        idx += 1
        date_components.append((num_str, unit))

    # Parse time part if T is present
    if idx < len(s) and s[idx] == 'T':
        had_T = True
        idx += 1

        expected_time_idx = 0
        while idx < len(s):
            if not s[idx].isdigit():
                raise ValueError(f"Expected digit at position {idx}")

            num_str = ''
            while idx < len(s) and s[idx].isdigit():
                num_str += s[idx]
                idx += 1

            if idx < len(s) and s[idx] in ('.', ','):
                num_str += s[idx]
                idx += 1
                if idx >= len(s) or not s[idx].isdigit():
                    raise ValueError("Expected digit after decimal separator")
                while idx < len(s) and s[idx].isdigit():
                    num_str += s[idx]
                    idx += 1

            if idx >= len(s):
                raise ValueError("Expected unit letter")

            unit = s[idx]
            if unit not in time_order:
                raise ValueError(f"Unexpected unit '{unit}' in time part")

            if time_order.index(unit) != expected_time_idx:
                raise ValueError(f"Units out of order: expected '{time_order[expected_time_idx]}', got '{unit}'")

            expected_time_idx += 1
            idx += 1
            time_components.append((num_str, unit))

    # Validation
    if not date_components and not time_components:
        raise ValueError("At least one component is required")

    if had_T and not time_components:
        raise ValueError("T must be followed by at least one time component")

    # Decimal rule: only the last component may have a decimal fraction
    all_components = date_components + time_components
    last_idx = len(all_components) - 1
    for i, (num_str, _unit) in enumerate(all_components):
        if i != last_idx and ('.' in num_str or ',' in num_str):
            raise ValueError("Only the last component may have a decimal fraction")

    # Calculate total seconds
    unit_seconds = {
        'Y': 365 * 86400,
        'W': 7 * 86400,
        'D': 86400,
        'H': 3600,
        'S': 1,
    }

    total = 0.0
    for i, (num_str, unit) in enumerate(all_components):
        value = float(num_str.replace(',', '.'))
        if unit == 'M':
            if i < len(date_components):
                total += value * 30 * 86400
            else:
                total += value * 60
        else:
            total += value * unit_seconds[unit]

    if negative:
        total = -total

    return total
```