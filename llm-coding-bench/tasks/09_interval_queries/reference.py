from bisect import bisect_right


def count_active(bookings, queries):
    starts = sorted(s for s, e in bookings if s < e)
    ends = sorted(e for s, e in bookings if s < e)
    return [bisect_right(starts, q) - bisect_right(ends, q) for q in queries]


def max_overlap(bookings):
    events = []
    for s, e in bookings:
        if s < e:
            events.append((s, 1))
            events.append((e, -1))
    events.sort()  # at equal time, -1 (end) before +1 (start)
    best, best_t, cur = 0, None, 0
    for t, d in events:
        cur += d
        if cur > best:
            best, best_t = cur, t
    return best, best_t
