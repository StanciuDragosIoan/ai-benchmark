This function is supposed to merge overlapping intervals but it is buggy:

```python
def merge_intervals(xs):
    xs.sort()
    out = [xs[0]]
    for s, e in xs[1:]:
        if s < out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out
```

Fix it so that: input is a list of `[start, end]` lists or tuples with start <= end, in any order; touching intervals (end == next start) merge; the result is a list of `[start, end]` lists sorted by start; an empty input returns `[]`; and the caller's input is never modified (not the outer list, not the inner lists). Provide the complete corrected function `merge_intervals`.
