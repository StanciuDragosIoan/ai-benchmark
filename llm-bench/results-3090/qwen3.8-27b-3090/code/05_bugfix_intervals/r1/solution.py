def merge_intervals(xs):
    if not xs:
        return []
    sorted_xs = sorted(xs, key=lambda x: x[0])
    out = [[sorted_xs[0][0], sorted_xs[0][1]]]
    for s, e in sorted_xs[1:]:
        if s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
