def merge_intervals(xs):
    if not xs:
        return []
    copied = [[s, e] for s, e in xs]
    copied.sort()
    out = [copied[0]]
    for s, e in copied[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
