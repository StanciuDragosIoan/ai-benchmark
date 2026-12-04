import heapq


def resolve(deps: dict[str, list[str]]) -> list[str]:
    # Collect all packages (keys + all dependency values)
    all_packages: set[str] = set(deps.keys())
    for dep_list in deps.values():
        for d in dep_list:
            all_packages.add(d)

    # in_degree[p] = number of packages that p depends on
    in_degree: dict[str, int] = {p: 0 for p in all_packages}
    # dependents[a] = list of packages that depend on a
    dependents: dict[str, list[str]] = {p: [] for p in all_packages}

    for p, dep_list in deps.items():
        for d in dep_list:
            in_degree[p] += 1
            dependents[d].append(p)

    # Min-heap for deterministic alphabetical ordering
    heap: list[str] = []
    for p in all_packages:
        if in_degree[p] == 0:
            heapq.heappush(heap, p)

    result: list[str] = []
    while heap:
        p = heapq.heappop(heap)
        result.append(p)
        for dependent in dependents[p]:
            in_degree[dependent] -= 1
            if in_degree[dependent] == 0:
                heapq.heappush(heap, dependent)

    if len(result) != len(all_packages):
        raise ValueError("cycle detected in dependency graph")

    return result
