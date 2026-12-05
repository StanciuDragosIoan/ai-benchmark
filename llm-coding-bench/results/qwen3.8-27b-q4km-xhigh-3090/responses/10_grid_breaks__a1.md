```python
from __future__ import annotations


def shortest_path(grid: list[str], k: int) -> int:
    h = len(grid)
    if h == 0:
        return -1

    w = len(grid[0])
    n = h * w
    if n == 0:
        return -1

    wall = bytearray(n)
    start = -1
    end = -1
    pos = 0

    for row in grid:
        for ch in row:
            if ch == "#":
                wall[pos] = 1
            elif ch == "S":
                start = pos
            elif ch == "E":
                end = pos
            pos += 1

    if start == -1 or end == -1:
        return -1
    if start == end:
        return 0

    neighbors = [None] * n
    for r in range(h):
        base = r * w
        for c in range(w):
            i = base + c
            nb = []
            if r > 0:
                nb.append(i - w)
            if r + 1 < h:
                nb.append(i + w)
            if c > 0:
                nb.append(i - 1)
            if c + 1 < w:
                nb.append(i + 1)
            neighbors[i] = nb

    shift = (n - 1).bit_length() or 1
    mask = (1 << shift) - 1

    visited = [bytearray(n) for _ in range(k + 1)]
    visited[0][start] = 1

    q = [start]
    head = 0
    steps = 0

    wall_l = wall
    neigh_l = neighbors
    vis_l = visited
    append = q.append
    end_l = end
    k_l = k
    shift_l = shift
    mask_l = mask

    while head < len(q):
        level_end = len(q)

        while head < level_end:
            state = q[head]
            head += 1

            idx = state & mask_l
            used = state >> shift_l

            if used == k_l:
                vis = vis_l[used]
                for nb in neigh_l[idx]:
                    if wall_l[nb]:
                        continue
                    if not vis[nb]:
                        if nb == end_l:
                            return steps + 1
                        vis[nb] = 1
                        append((used << shift_l) | nb)
            else:
                vis0 = vis_l[used]
                used1 = used + 1
                vis1 = vis_l[used1]

                for nb in neigh_l[idx]:
                    if wall_l[nb]:
                        if not vis1[nb]:
                            if nb == end_l:
                                return steps + 1
                            vis1[nb] = 1
                            append((used1 << shift_l) | nb)
                    else:
                        if not vis0[nb]:
                            if nb == end_l:
                                return steps + 1
                            vis0[nb] = 1
                            append((used << shift_l) | nb)

        steps += 1

    return -1
```