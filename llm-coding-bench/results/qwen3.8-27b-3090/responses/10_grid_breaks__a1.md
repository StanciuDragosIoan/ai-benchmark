```python
from collections import deque


def shortest_path(grid: list[str], k: int) -> int:
    rows = len(grid)
    if rows == 0:
        return -1
    cols = len(grid[0])

    start = None
    end = None
    for r in range(rows):
        row = grid[r]
        for c in range(cols):
            if row[c] == 'S':
                start = (r, c)
            elif row[c] == 'E':
                end = (r, c)

    if start is None or end is None:
        return -1

    sr, sc = start
    er, ec = end

    # visited[r][c][w] where w is number of wall cells entered so far
    visited = [[[False] * (k + 1) for _ in range(cols)] for _ in range(rows)]

    queue = deque()
    queue.append((sr, sc, 0))
    visited[sr][sc][0] = True
    steps = 0

    directions = (0, 1, 0, -1, 1, 0, -1, 0)  # flat: dr,dc pairs

    while queue:
        for _ in range(len(queue)):
            r, c, w = queue.popleft()
            if r == er and c == ec:
                return steps
            # 4 neighbors
            nr = r - 1
            if nr >= 0:
                if grid[nr][c] == '#':
                    nw = w + 1
                    if nw <= k and not visited[nr][c][nw]:
                        visited[nr][c][nw] = True
                        queue.append((nr, c, nw))
                else:
                    if not visited[nr][c][w]:
                        visited[nr][c][w] = True
                        queue.append((nr, c, w))
            nr = r + 1
            if nr < rows:
                if grid[nr][c] == '#':
                    nw = w + 1
                    if nw <= k and not visited[nr][c][nw]:
                        visited[nr][c][nw] = True
                        queue.append((nr, c, nw))
                else:
                    if not visited[nr][c][w]:
                        visited[nr][c][w] = True
                        queue.append((nr, c, w))
            nc = c - 1
            if nc >= 0:
                if grid[r][nc] == '#':
                    nw = w + 1
                    if nw <= k and not visited[r][nc][nw]:
                        visited[r][nc][nw] = True
                        queue.append((r, nc, nw))
                else:
                    if not visited[r][nc][w]:
                        visited[r][nc][w] = True
                        queue.append((r, nc, w))
            nc = c + 1
            if nc < cols:
                if grid[r][nc] == '#':
                    nw = w + 1
                    if nw <= k and not visited[r][nc][nw]:
                        visited[r][nc][nw] = True
                        queue.append((r, nc, nw))
                else:
                    if not visited[r][nc][w]:
                        visited[r][nc][w] = True
                        queue.append((r, nc, w))
        steps += 1

    return -1
```