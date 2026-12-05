```python
def parse_duration(s: str) -> float:
    """Parse an ISO 8601 duration string and return total seconds as a float."""
    if not s or any(c.isspace() for c in s):
        raise ValueError("Invalid duration: empty or contains whitespace")

    sign = 1
    i = 0
    if s[0] == '-':
        sign = -1
        i = 1

    if i >= len(s) or s[i] != 'P':
        raise ValueError("Duration must start with 'P'")
    i += 1

    if i >= len(s):
        raise ValueError("At least one component is required")

    total_seconds = 0.0
    has_component = False
    component_count = 0
    decimal_positions = []

    def _parse_number(pos):
        """Parse a non-negative number (integer or decimal) starting at pos.
        Returns (value, new_pos, is_decimal)."""
        start = pos
        is_decimal = False
        while pos < len(s) and s[pos].isdigit():
            pos += 1
        if pos < len(s) and s[pos] in ('.', ','):
            is_decimal = True
            pos += 1
            if pos >= len(s) or not s[pos].isdigit():
                raise ValueError("Invalid number: expected digit after decimal separator")
            while pos < len(s) and s[pos].isdigit():
                pos += 1
        num_str = s[start:pos].replace(',', '.')
        return float(num_str), pos, is_decimal

    # Date components in required order: Y, M, W, D
    date_units = [('Y', 365 * 86400), ('M', 30 * 86400), ('W', 7 * 86400), ('D', 86400)]
    for unit, mult in date_units:
        if i < len(s) and s[i].isdigit():
            num, i, is_decimal = _parse_number(i)
            if i >= len(s) or s[i] != unit:
                raise ValueError(f"Expected '{unit}' after number")
            i += 1
            total_seconds += num * mult
            has_component = True
            component_count += 1
            if is_decimal:
                decimal_positions.append(component_count)

    # Optional time part
    if i < len(s) and s[i] == 'T':
        i += 1
        if i >= len(s):
            raise ValueError("'T' must be followed by at least one time component")

        time_units = [('H', 3600), ('M', 60), ('S', 1)]
        has_time = False
        for unit, mult in time_units:
            if i < len(s) and s[i].isdigit():
                num, i, is_decimal = _parse_number(i)
                if i >= len(s) or s[i] != unit:
                    raise ValueError(f"Expected '{unit}' after number")
                i += 1
                total_seconds += num * mult
                has_component = True
                has_time = True
                component_count += 1
                if is_decimal:
                    decimal_positions.append(component_count)

        if not has_time:
            raise ValueError("'T' must be followed by at least one time component")

    if not has_component:
        raise ValueError("At least one component is required")

    if i != len(s):
        raise ValueError("Unexpected characters in duration")

    # Only the last component may have a decimal fraction
    if decimal_positions:
        if len(decimal_positions) > 1 or decimal_positions[-1] != component_count:
            raise ValueError("Only the last component may have a decimal fraction")

    return sign * total_seconds
```