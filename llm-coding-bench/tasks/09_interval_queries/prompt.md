Write a Python module that will be saved as `solution.py`.

Bookings are half-open integer intervals `(start, end)`: a booking covers time `t` when `start <= t < end`. A booking with `start == end` covers nothing. You may assume `start <= end`.

Implement:

1. `count_active(bookings: list[tuple[int, int]], queries: list[int]) -> list[int]`: for each query time, the number of bookings covering it, in query order.
2. `max_overlap(bookings: list[tuple[int, int]]) -> tuple[int, int | None]`: the maximum number of bookings covering a single time, and the earliest time at which that maximum is reached. If no booking covers any time, return `(0, None)`.

Limits: up to 200 000 bookings and 200 000 queries, times are integers between -10^9 and 10^9. Each function must finish in under 2 seconds for the largest inputs in CPython. Standard library only.
