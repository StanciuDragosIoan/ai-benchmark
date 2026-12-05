```python
class MissingDependency(Exception):
    def __init__(self, package: str, required_by: str | None):
        self.package = package
        self.required_by = required_by
        super().__init__(
            f"Missing dependency: {package}"
            + (f" (required by {required_by})" if required_by else "")
        )


class CycleError(Exception):
    def __init__(self, cycle: list[str]):
        self.cycle = cycle
        super().__init__(f"Cycle detected: {' -> '.join(cycle)}")


def resolve(packages: dict[str, list[str]], targets: list[str]) -> list[str]:
    result: list[str] = []
    emitted: set[str] = set()

    for target in targets:
        if target in emitted:
            continue
        if target not in packages:
            raise MissingDependency(target, None)

        # Iterative DFS post-order (avoids RecursionError on deep chains)
        stack: list[tuple[str, int]] = [(target, 0)]
        in_stack: set[str] = {target}
        path: list[str] = [target]

        while stack:
            pkg, idx = stack[-1]
            deps = packages[pkg]

            if idx < len(deps):
                # Advance this frame's dependency index
                stack[-1] = (pkg, idx + 1)
                dep = deps[idx]

                if dep in emitted:
                    continue
                if dep not in packages:
                    raise MissingDependency(dep, pkg)
                if dep in in_stack:
                    cycle = path[path.index(dep):] + [dep]
                    raise CycleError(cycle)

                stack.append((dep, 0))
                in_stack.add(dep)
                path.append(dep)
            else:
                # All dependencies processed — emit this package
                stack.pop()
                in_stack.discard(pkg)
                path.pop()
                result.append(pkg)
                emitted.add(pkg)

    return result
```