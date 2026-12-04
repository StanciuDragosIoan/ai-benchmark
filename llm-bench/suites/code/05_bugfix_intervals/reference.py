def merge_intervals(xs):
    out = []
    for s, e in sorted((tuple(x) for x in xs)):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
