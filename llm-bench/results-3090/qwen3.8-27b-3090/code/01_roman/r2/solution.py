"""Roman numeral conversion module (1..3999, standard subtractive form)."""

_ROMAN_VALUES = [1000, 900, 500, 400, 100, 90, 50, 40, 10, 9, 5, 4, 1]
_ROMAN_SYMBOLS = ['M', 'CM', 'D', 'CD', 'C', 'XC', 'L', 'XL', 'X', 'IX', 'V', 'IV', 'I']
_CHAR_VALUES = {'I': 1, 'V': 5, 'X': 10, 'L': 50, 'C': 100, 'D': 500, 'M': 1000}
_VALID_CHARS = frozenset('IVXLCDM')


def to_roman(n: int) -> str:
    """Convert an integer (1..3999) to a standard subtractive Roman numeral string."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"Expected an int, got {type(n).__name__}")
    if not 1 <= n <= 3999:
        raise ValueError(f"Value {n} is out of range 1..3999")

    parts: list[str] = []
    for value, symbol in zip(_ROMAN_VALUES, _ROMAN_SYMBOLS):
        while n >= value:
            parts.append(symbol)
            n -= value
    return ''.join(parts)


def from_roman(s: str) -> int:
    """Convert a canonical Roman numeral string to an integer (1..3999).

    Accepts upper- or lower-case input.  Raises ValueError for empty strings,
    invalid characters, or non-canonical forms (e.g. "IIII", "VX", "IC").
    """
    if not isinstance(s, str):
        raise ValueError(f"Expected a str, got {type(s).__name__}")
    if len(s) == 0:
        raise ValueError("Roman numeral string must not be empty")

    upper = s.upper()

    for ch in upper:
        if ch not in _VALID_CHARS:
            raise ValueError(f"Invalid character '{ch}' in Roman numeral")

    # Left-to-right parse: subtract when a smaller value precedes a larger one.
    total = 0
    for i, ch in enumerate(upper):
        val = _CHAR_VALUES[ch]
        if i + 1 < len(upper) and val < _CHAR_VALUES[upper[i + 1]]:
            total -= val
        else:
            total += val

    if not 1 <= total <= 3999:
        raise ValueError(f"Parsed value {total} is out of range 1..3999")

    # Canonical-form check: re-encoding must reproduce the same string.
    canonical = to_roman(total)
    if upper != canonical:
        raise ValueError(f"Non-canonical Roman numeral: '{s}'")

    return total
