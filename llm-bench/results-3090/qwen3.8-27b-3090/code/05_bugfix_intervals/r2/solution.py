def merge_intervals(xs):
    if not xs:
        return []
    sorted_intervals = sorted([list(interval) for interval in xs])
    out = [sorted_intervals[0]]
    for s, e in sorted_intervals[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
