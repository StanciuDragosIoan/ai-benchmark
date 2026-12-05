```python
from collections import deque

def shortest_path(grid: list[str], k: int) -> int:
    rows = len(grid)
    cols = len(grid[0]) if rows else 0

    sr = sc = er = ec = -1
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == 'S':
                sr, sc = r, c
            elif grid[r][c] == 'E':
                er, ec = r, c

    if sr == er and sc == ec:
        return 0

    # visited[r][c][w] = True means we've reached (r,c) having used w wall-steps
    visited = [[[False] * (k + 1) for _ in range(cols)] for _ in range(rows)]

    queue = deque()
    queue.append((sr, sc, 0))
    visited[sr][sc][0] = True

    steps = 0
    dirs = (0, 1, 0, -1, 1, 0, -1, 0)  # flat for speed

    while queue:
        steps += 1
        for _ in range(len(queue)):
            r, c, w = queue.popleft()
            for i in range(4):
                nr = r + dirs[i]
                nc = c + dirs[i + 1]
                if 0 <= nr < rows and 0 <= nc < cols:
                    if grid[nr][nc] == '#':
                        nw = w + 1
                        if nw <= k and not visited[nr][nc][nw]:
                            if nr == er and nc == ec:
                                return steps
                            visited[nr][nc][nw] = True
                            queue.append((nr, nc, nw))
                    else:
                        if not visited[nr][nc][w]:
                            if nr == er and nc == ec:
                                return steps
                            visited[nr][nc][w] = True
                            queue.append((nr, nc, w))

    return -1
```