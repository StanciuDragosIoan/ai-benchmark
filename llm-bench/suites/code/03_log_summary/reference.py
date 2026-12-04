from collections import Counter

LEVELS = {"DEBUG", "INFO", "WARN", "ERROR"}


def summarize(lines):
    counts, src = Counter(), Counter()
    for line in lines:
        parts = line.split(None, 3)
        if len(parts) < 3 or parts[1] not in LEVELS:
            continue
        counts[parts[1]] += 1
        if parts[1] in ("WARN", "ERROR"):
            src[parts[2]] += 1
    top = sorted(src.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return {"counts": dict(counts), "top_sources": top}
