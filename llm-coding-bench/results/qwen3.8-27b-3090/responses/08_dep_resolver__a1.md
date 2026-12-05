```python
class MissingDependency(Exception):
    def __init__(self, package: str, required_by: str | None):
        self.package = package
        self.required_by = required_by
        super().__init__(
            f"Missing dependency: {package}"
            + (f" (required by {required_by})" if required_by is not None else "")
        )


class CycleError(Exception):
    def __init__(self, cycle: list[str]):
        self.cycle = cycle
        super().__init__(f"Dependency cycle: {' -> '.join(cycle)}")


def resolve(packages: dict[str, list[str]], targets: list[str]) -> list[str]:
    emitted: set[str] = set()
    result: list[str] = []

    for target in targets:
        if target in emitted:
            continue

        if target not in packages:
            raise MissingDependency(target, None)

        # Iterative DFS post-order using an explicit stack
        # Frame: [package, next_dep_index, required_by]
        stack: list[list] = [[target, 0, None]]
        path: list[str] = [target]
        path_index: dict[str, int] = {target: 0}
        visiting: set[str] = {target}

        while stack:
            frame = stack[-1]
            pkg = frame[0]
            dep_idx = frame[1]
            required_by = frame[2]
            deps = packages[pkg]

            if dep_idx < len(deps):
                dep = deps[dep_idx]
                frame[1] = dep_idx + 1

                if dep in emitted:
                    continue

                if dep in visiting:
                    idx = path_index[dep]
                    cycle = path[idx:] + [dep]
                    raise CycleError(cycle)

                if dep not in packages:
                    raise MissingDependency(dep, pkg)

                stack.append([dep, 0, pkg])
                path.append(dep)
                path_index[dep] = len(path) - 1
                visiting.add(dep)
            else:
                # All dependencies processed; emit this package
                stack.pop()
                path.pop()
                del path_index[pkg]
                visiting.discard(pkg)
                emitted.add(pkg)
                result.append(pkg)

    return result
```