import random
import time
from collections import deque

from solution import shortest_path


def brute(grid, k):
    h, w = len(grid), len(grid[0])
    for r in range(h):
        for c in range(w):
            if grid[r][c] == "S":
                s = (r, c)
    seen = {(s, k)}
    q = deque([(s, k, 0)])
    while q:
        (r, c), rem, d = q.popleft()
        if grid[r][c] == "E":
            return d
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < h and 0 <= nc < w:
                nrem = rem - (grid[nr][nc] == "#")
                if nrem >= 0 and ((nr, nc), nrem) not in seen:
                    seen.add(((nr, nc), nrem))
                    q.append(((nr, nc), nrem, d + 1))
    return -1


def test_open():
    assert shortest_path(["S..", "...", "..E"], 0) == 4


def test_adjacent_and_single_row():
    assert shortest_path(["SE"], 0) == 1
    assert shortest_path(["S#E"], 0) == -1
    assert shortest_path(["S#E"], 1) == 2
    assert shortest_path(["S##E"], 1) == -1
    assert shortest_path(["S##E"], 2) == 3


def test_detour_vs_break():
    g = [
        "S#E",
        ".#.",
        "...",
    ]
    assert shortest_path(g, 0) == 6
    assert shortest_path(g, 1) == 2


def test_naive_visited_trap():
    # Reaching the cell next to the gate cheaply by breaking a wall early
    # must not block the path that saves the break for later.
    g = [
        "S.#....",
        ".#.###.",
        "...#E#.",
        "####.##",
    ]
    for k in range(4):
        assert shortest_path(g, k) == brute(g, k)
    g2 = [
        "S#...",
        ".##.#",
        "...##",
        "###.E",
    ]
    for k in range(4):
        assert shortest_path(g2, k) == brute(g2, k)


def test_random_against_brute():
    rnd = random.Random(3)
    for _ in range(300):
        h, w = rnd.randint(1, 8), rnd.randint(2, 8)
        cells = [["#" if rnd.random() < 0.4 else "." for _ in range(w)] for _ in range(h)]
        pos = rnd.sample(range(h * w), 2)
        cells[pos[0] // w][pos[0] % w] = "S"
        cells[pos[1] // w][pos[1] % w] = "E"
        g = ["".join(row) for row in cells]
        k = rnd.randint(0, 3)
        assert shortest_path(g, k) == brute(g, k), (g, k)


def _maze(seed, n, density):
    rnd = random.Random(seed)
    cells = [["#" if rnd.random() < density else "." for _ in range(n)] for _ in range(n)]
    cells[0][0] = "S"
    cells[n - 1][n - 1] = "E"
    return ["".join(r) for r in cells]


def test_performance_dense():
    g = _maze(11, 200, 0.45)
    t0 = time.perf_counter()
    r = shortest_path(g, 6)
    elapsed = time.perf_counter() - t0
    assert r == brute(g, 6)
    assert elapsed < 3.0, elapsed


def test_performance_unreachable():
    # E is walled off by 7 rows of walls -> unreachable with k=6
    g = ["S" + "." * 199] + ["." * 200] * 191 + ["#" * 200] * 7 + ["." * 199 + "E"]
    t0 = time.perf_counter()
    assert shortest_path(g, 6) == -1
    assert time.perf_counter() - t0 < 3.0
