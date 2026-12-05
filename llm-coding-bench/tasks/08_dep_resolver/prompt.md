Write a Python module that will be saved as `solution.py`.

Implement a dependency resolver:

```python
class MissingDependency(Exception):
    def __init__(self, package: str, required_by: str | None): ...  # store both as attributes

class CycleError(Exception):
    def __init__(self, cycle: list[str]): ...  # store as attribute `cycle`

def resolve(packages: dict[str, list[str]], targets: list[str]) -> list[str]: ...
```

`packages` maps each package name to the list of names it depends on. `resolve` returns an install order containing every package needed by `targets` (the targets and everything they depend on, directly or indirectly), each exactly once, with every package after all of its dependencies. Packages not needed by the targets are not included.

The order must be exactly the following depth-first post-order: process the targets in the given order; to process a package that has not been emitted yet, first process each of its dependencies in their listed order, then emit the package. Already-emitted packages are skipped.

Errors:
- A name that is not a key of `packages` (a target, or a dependency) raises `MissingDependency(name, required_by)`, where `required_by` is the package that lists it, or `None` if it is a target. Raise it at the moment the depth-first walk reaches that name.
- A cycle raises `CycleError(cycle)`, where `cycle` is the path in the current depth-first chain from the first occurrence of the repeated package to the repeated package again, for example `["b", "c", "d", "b"]`. A package that depends on itself gives `["a", "a"]`. Raise it at the moment the walk finds it.

Dependency chains can be 100 000 packages deep; this must not crash with `RecursionError`.
