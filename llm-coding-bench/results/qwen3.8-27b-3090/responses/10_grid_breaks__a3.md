```python
from collections import deque

def shortest_path(grid: list[str], k: int) -> int:
    rows = len(grid)
    cols = len(grid[0])

    sr = sc = er = ec = -1
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 'S':
                sr, sc = r, c
            elif grid[r][c] == 'E':
                er, ec = r, c

    # visited[r][c][w] = True if we've been at (r,c) with w wall-steps used
    visited = [[[False] * (k + 1) for _ in range(cols)] for _ in range(rows)]

    queue = deque()
    queue.append((sr, sc, 0, 0))  # row, col, walls_used, steps
    visited[sr][sc][0] = True

    dirs = (0, 1, 0, -1, 1, 0, -1, 0)

    while queue:
        r, c, w, steps = queue.popleft()

        if r == er and c == ec:
            return steps

        for i in range(4):
            nr = r + dirs[i]
            nc = c + dirs[i + 1]
            if 0 <= nr < rows and 0 <= nc < cols:
                if grid[nr][nc] == '#':
                    nw = w + 1
                    if nw <= k and not visited[nr][nc][nw]:
                        visited[nr][nc][nw] = True
                        queue.append((nr, nc, nw, steps + 1))
                else:
                    if not visited[nr][nc][w]:
                        visited[nr][nc][w] = True
                        queue.append((nr, nc, w, steps + 1))

    return -1
```