"""Roman numeral conversion module (standard subtractive form, 1..3999)."""

_ROMAN_TABLE = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]

_ROMAN_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
_VALID_CHARS = frozenset("IVXLCDM")


def to_roman(n: int) -> str:
    """Convert an integer (1..3999) to a standard subtractive Roman numeral.

    Raises:
        ValueError: if *n* is not an int (bool excluded) or is outside 1..3999.
    """
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"Expected int, got {type(n).__name__}")
    if not 1 <= n <= 3999:
        raise ValueError(f"Value {n} is outside the valid range 1..3999")

    parts: list[str] = []
    for value, numeral in _ROMAN_TABLE:
        while n >= value:
            parts.append(numeral)
            n -= value
    return "".join(parts)


def from_roman(s: str) -> int:
    """Convert a Roman numeral string to an integer.

    Accepts upper- or lower-case input.  The numeral must be in canonical
    (standard subtractive) form.

    Raises:
        ValueError: if *s* is not a string, is empty, contains non-Roman
            characters, represents a value outside 1..3999, or is not in
            canonical form (e.g. "IIII", "VX", "IC").
    """
    if not isinstance(s, str):
        raise ValueError(f"Expected str, got {type(s).__name__}")
    if not s:
        raise ValueError("Empty string is not a valid Roman numeral")

    upper = s.upper()
    if any(c not in _VALID_CHARS for c in upper):
        raise ValueError(f"Invalid Roman numeral characters in {s!r}")

    # Standard left-to-right parse with subtractive rule.
    total = 0
    for i, ch in enumerate(upper):
        val = _ROMAN_VALUES[ch]
        if i + 1 < len(upper) and val < _ROMAN_VALUES[upper[i + 1]]:
            total -= val
        else:
            total += val

    if not 1 <= total <= 3999:
        raise ValueError(f"Value {total} is outside the valid range 1..3999")

    # Canonical-form check: round-trip must be identical.
    if to_roman(total) != upper:
        raise ValueError(f"Non-canonical Roman numeral: {s!r}")

    return total
