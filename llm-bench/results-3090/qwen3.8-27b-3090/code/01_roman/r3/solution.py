"""Roman numeral conversion module.

Provides:
    to_roman(n)   – int (1..3999) → canonical Roman numeral string
    from_roman(s) – canonical Roman numeral string (any case) → int
"""

_ROMAN_TABLE: list[tuple[int, str]] = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]

_ROMAN_VALUES: dict[str, int] = {
    "I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000,
}


def to_roman(n: int) -> str:
    """Convert an integer (1..3999) to its canonical Roman numeral.

    Raises:
        ValueError: if *n* is not an ``int`` (bool excluded) or is outside 1..3999.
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
    """Convert a canonical Roman numeral string to an integer.

    Accepts upper- or lower-case input.

    Raises:
        ValueError: if *s* is not a string, is empty, contains non-Roman
            characters, represents a value outside 1..3999, or is not in
            canonical (standard subtractive) form.
    """
    if not isinstance(s, str):
        raise ValueError(f"Expected str, got {type(s).__name__}")
    if not s:
        raise ValueError("Empty string is not a valid Roman numeral")

    upper = s.upper()
    for ch in upper:
        if ch not in _ROMAN_VALUES:
            raise ValueError(f"Invalid character {ch!r} in Roman numeral")

    # Standard left-to-right (here right-to-left) parsing
    total = 0
    prev = 0
    for ch in reversed(upper):
        val = _ROMAN_VALUES[ch]
        if val < prev:
            total -= val
        else:
            total += val
        prev = val

    if not 1 <= total <= 3999:
        raise ValueError(f"{s!r} does not represent a value in range 1..3999")

    # Canonical-form check: round-trip must be identical
    if to_roman(total) != upper:
        raise ValueError(f"{s!r} is not a canonical Roman numeral")

    return total
