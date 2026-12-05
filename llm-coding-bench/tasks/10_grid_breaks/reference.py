from collections import deque


def shortest_path(grid, k):
    h, w = len(grid), len(grid[0])
    flat = "".join(grid)
    start, end = flat.index("S"), flat.index("E")
    if start == end:
        return 0
    wall = [c == "#" for c in flat]
    best = [-1] * (h * w)  # max remaining breaks seen at a cell
    best[start] = k
    q = deque([(start, k, 0)])
    while q:
        pos, rem, dist = q.popleft()
        r, c = divmod(pos, w)
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < h and 0 <= nc < w:
                npos = nr * w + nc
                nrem = rem - wall[npos]
                if nrem < 0 or nrem <= best[npos]:
                    continue
                if npos == end:
                    return dist + 1
                best[npos] = nrem
                q.append((npos, nrem, dist + 1))
    return -1
