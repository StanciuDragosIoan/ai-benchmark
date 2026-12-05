Write a Python module that will be saved as `solution.py`.

Implement `shortest_path(grid: list[str], k: int) -> int`.

`grid` is a rectangle of characters: `.` open cell, `#` wall, `S` start (exactly one), `E` end (exactly one). From a cell you can move one step up, down, left or right, staying inside the grid. You may step into a wall cell, but at most `k` times in total along the whole path (each entry into a wall cell uses one; entering the same wall cell again uses another). `S` and `E` are open cells.

Return the minimum number of steps from `S` to `E`, or `-1` if it is impossible.

Limits: grid up to 200 x 200, `0 <= k <= 6`. Must finish in under 3 seconds in CPython for the largest inputs. Standard library only.
