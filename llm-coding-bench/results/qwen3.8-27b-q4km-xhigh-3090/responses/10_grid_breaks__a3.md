```python
from __future__ import annotations
from collections import deque


def shortest_path(grid: list[str], k: int) -> int:
    if not grid or not grid[0]:
        return -1
    if k < 0:
        return -1

    n = len(grid)
    m = len(grid[0])
    total = n * m

    wall = bytearray(total)
    start = -1
    end = -1

    for r, row in enumerate(grid):
        base = r * m
        for c, ch in enumerate(row):
            idx = base + c
            if ch == '#':
                wall[idx] = 1
            elif ch == 'S':
                start = idx
            elif ch == 'E':
                end = idx

    if start < 0 or end < 0:
        return -1
    if start == end:
        return 0

    if k >= wall.count(1):
        sr, sc = divmod(start, m)
        er, ec = divmod(end, m)
        return abs(sr - er) + abs(sc - ec)

    neighbors = [[] for _ in range(total)]
    for r in range(n):
        base = r * m
        for c in range(m):
            idx = base + c
            if r > 0:
                neighbors[idx].append(idx - m)
            if r + 1 < n:
                neighbors[idx].append(idx + m)
            if c > 0:
                neighbors[idx].append(idx - 1)
            if c + 1 < m:
                neighbors[idx].append(idx + 1)

    shift = (total - 1).bit_length() or 1
    mask = (1 << shift) - 1

    visited = [bytearray(total) for _ in range(k + 1)]
    q = deque([start])
    visited[0][start] = 1

    dist = 0
    popleft = q.popleft
    append = q.append
    neigh = neighbors
    wall_b = wall
    visited_l = visited
    end_idx = end
    k_val = k
    shift_val = shift
    mask_val = mask

    while q:
        for _ in range(len(q)):
            state = popleft()
            used = state >> shift_val
            idx = state & mask_val

            for nb in neigh[idx]:
                nu = used + wall_b[nb]
                if nu <= k_val:
                    vis = visited_l[nu]
                    if not vis[nb]:
                        if nb == end_idx:
                            return dist + 1
                        vis[nb] = 1
                        append((nu << shift_val) | nb)

        dist += 1

    return -1
```