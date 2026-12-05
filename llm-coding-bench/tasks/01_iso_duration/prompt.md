Write a Python module that will be saved as `solution.py`.

Implement `parse_duration(s: str) -> float`, which parses an ISO 8601 duration and returns the total number of seconds.

Format: `P[nY][nM][nW][nD][T[nH][nM][nS]]`
- Units: Y = 365 days, M (before `T`) = 30 days, W = 7 days, D = 1 day, H = hour, M (after `T`) = minute, S = second.
- Components must appear in exactly this order, each at most once.
- Each number is a non-negative integer, except that the **last** component present may have a decimal fraction: digits, then `.` or `,`, then digits (e.g. `1.5`, `0,25`).
- An optional leading `-` negates the whole duration (e.g. `-PT5M` is -300).
- At least one component is required. If `T` is present, at least one time component (H, M or S) must follow it.
- Letters are uppercase only. No whitespace is allowed anywhere.

Raise `ValueError` for any input that does not follow these rules.

Examples: `parse_duration("PT1H30M") == 5400`, `parse_duration("P1W") == 604800`, `parse_duration("PT0,5H") == 1800`.
