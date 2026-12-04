import heapq
from typing import dict, list


def resolve(deps: dict[str, list[str]]) -> list[str]:
    # Collect all packages (keys and all values)
    all_packages: set[str] = set(deps.keys())
    for lst in deps.values():
        all_packages.update(lst)

    # in_degree[p] = number of prerequisites p still needs
    in_degree: dict[str, int] = {p: 0 for p in all_packages}
    # dependents[d] = packages that list d as a dependency
    dependents: dict[str, list[str]] = {p: [] for p in all_packages}

    for x, dep_list in deps.items():
        for d in dep_list:
            in_degree[x] += 1
            dependents[d].append(x)

    # Min-heap for deterministic alphabetical selection among ready packages
    heap: list[str] = [p for p in all_packages if in_degree[p] == 0]
    heapq.heapify(heap)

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
