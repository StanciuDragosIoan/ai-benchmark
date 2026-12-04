Write `parse_duration(s: str) -> int` that converts an ISO 8601 duration to a whole number of seconds.

Supported designators, in this order only: `P` then optional `nW`, `nD`, then optionally `T` followed by optional `nH`, `nM`, `nS`. All numbers are non-negative integers. 1W = 7 days. Examples: `PT90S` -> 90, `P1DT2H30M5S` -> 95405, `P2W` -> 1209600, `PT0S` -> 0.

Raise `ValueError` for anything else: empty string, `P` or `PT` alone, a `T` with no time component (`P1DT`), years or months (`P1Y`, `P1M`), wrong order (`PT5S1M`), lowercase, decimals, missing `P`, trailing characters.
Only the standard library.
