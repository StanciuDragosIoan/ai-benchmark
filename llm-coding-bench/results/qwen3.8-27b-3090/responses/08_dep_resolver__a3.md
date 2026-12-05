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
    result: list[str] = []
    emitted: set[str] = set()
    in_stack: set[str] = set()
    stack_order: list[str] = []
    stack: list[list] = []  # each frame: [pkg, required_by, next_dep_index]

    for target in targets:
        # Attempt to push the target onto the DFS stack
        if target not in packages:
            raise MissingDependency(target, None)
        if target not in emitted:
            if target in in_stack:
                idx = stack_order.index(target)
                raise CycleError(stack_order[idx:] + [target])
            in_stack.add(target)
            stack_order.append(target)
            stack.append([target, None, 0])

        # Process the stack until empty (drain this target's subtree)
        while stack:
            frame = stack[-1]
            pkg = frame[0]
            deps = packages[pkg]

            if frame[2] < len(deps):
                next_dep = deps[frame[2]]
                frame[2] += 1
                # Attempt to push the next dependency
                if next_dep not in packages:
                    raise MissingDependency(next_dep, pkg)
                if next_dep not in emitted:
                    if next_dep in in_stack:
                        idx = stack_order.index(next_dep)
                        raise CycleError(stack_order[idx:] + [next_dep])
                    in_stack.add(next_dep)
                    stack_order.append(next_dep)
                    stack.append([next_dep, pkg, 0])
            else:
                # All dependencies resolved; emit this package
                stack.pop()
                in_stack.discard(pkg)
                stack_order.pop()
                emitted.add(pkg)
                result.append(pkg)

    return result
```