def summarize(lines: list[str]) -> dict:
    valid_levels = {"DEBUG", "INFO", "WARN", "ERROR"}
    counts: dict[str, int] = {}
    source_counts: dict[str, int] = {}

    for line in lines:
        fields = line.split()
        if len(fields) < 3:
            continue
        level = fields[1]
        if level not in valid_levels:
            continue
        source = fields[2]

        counts[level] = counts.get(level, 0) + 1

        if level in ("WARN", "ERROR"):
            source_counts[source] = source_counts.get(source, 0) + 1

    top_sources = sorted(source_counts.items(), key=lambda x: (-x[1], x[0]))[:3]

    return {"counts": counts, "top_sources": top_sources}
