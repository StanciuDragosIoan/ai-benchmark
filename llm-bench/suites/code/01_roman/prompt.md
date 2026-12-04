Write a Python module with two functions:

- `to_roman(n: int) -> str` converts 1..3999 to a Roman numeral in standard subtractive form (4 -> IV, 1994 -> MCMXCIV).
- `from_roman(s: str) -> int` converts a Roman numeral back. It accepts upper or lower case.

Both raise `ValueError` for invalid input: `to_roman` for values outside 1..3999 or non-int; `from_roman` for empty strings, characters that are not Roman numerals, and non-canonical forms such as "IIII", "VX" or "IC".
Only the standard library.
