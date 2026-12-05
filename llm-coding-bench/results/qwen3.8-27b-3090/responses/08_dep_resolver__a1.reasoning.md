Let me analyze the requirements carefully:

1. **`MissingDependency`** exception: stores `package` and `required_by` as attributes.
2. **`CycleError`** exception: stores `cycle` as attribute.
3. **`resolve(packages, targets)`** function:
   - Returns install order (dependencies before dependents)
   - Only includes packages needed by targets
   - Each package exactly once
   - Specific DFS post-order: process targets in given order, for each unemitted package, process its deps in listed order, then emit the package. Skip already-emitted.
   - Errors:
     - `MissingDependency(name, required_by)` - raised when DFS reaches a name not in `packages`. `required_by` is the package listing it, or `None` if it's a target.
     - `CycleError(cycle)` - cycle is the path from first occurrence of repeated package to the repeated package again. E.g., `["b", "c", "d", "b"]`. Self-dependency: `["a", "a"]`.
   - Must handle 100,000 deep chains without RecursionError → iterative DFS.

Let me think about the iterative DFS implementation:

The algorithm is:
- For each target in order:
  - If already emitted, skip
  - Otherwise, do DFS post-order:
    - For a package, first process each dependency in listed order, then emit the package
    - Skip already-emitted packages
    - If a package is not in `packages`, raise MissingDependency
    - If a cycle is detected, raise CycleError

The tricky part is doing this iteratively while maintaining the exact DFS post-order and detecting cycles correctly.

Let me think about the iterative DFS:

I need to simulate a recursive DFS iteratively. The recursive version would be:

```python
def visit(pkg, required_by, stack):
    if pkg in emitted:
        return
    if pkg in visiting:  # cycle
        # find cycle in stack
        idx = stack.index(pkg)
        cycle = stack[idx:] + [pkg]
        raise CycleError(cycle)
    if pkg not in packages:
        raise MissingDependency(pkg, required_by)
    visiting.add(pkg)
    stack.append(pkg)
    for dep in packages[pkg]:
        visit(dep, pkg, stack)
    stack.pop()
    visiting.discard(pkg)
    emitted.add(pkg)
    result.append(pkg)
```

Wait, let me reconsider the cycle detection. The cycle is "the path in the current depth-first chain from the first occurrence of the repeated package to the repeated package again". So if we're at `b -> c -> d -> b`, the cycle is `["b", "c", "d", "b"]`.

So I need to track the current path (stack). When I encounter a package that's already in the current path (visiting set), I find where it first appears in the path and the cycle is from that point to the end, plus the package again.

Let me think about the iterative version:

I'll use a stack of frames. Each frame represents a package being processed. I need to track:
- The current package
- The index of the next dependency to process
- The required_by (for error reporting)

Actually, let me think more carefully. The "stack" for cycle detection is the current DFS path. Let me use:

- `emitted`: set of already-emitted packages
- `result`: list of emitted packages in order
- `path`: list representing the current DFS path (for cycle detection)
- `stack`: list of (package, dep_index, required_by) for the iterative DFS

Wait, I need to be more careful. Let me re-read the spec:

"process the targets in the given order; to process a package that has not been emitted yet, first process each of its dependencies in their listed order, then emit the package. Already-emitted packages are skipped."

So the algorithm is:
1. For each target in order:
   - If target is already emitted, skip
   - Otherwise, DFS post-order starting from target

The DFS post-order for a package P:
- For each dependency D of P (in listed order):
  - If D is already emitted, skip
  - Otherwise, DFS post-order starting from D
- Emit P

Now for the iterative version, I'll use a stack. Each entry on the stack represents a "frame" of the DFS.

Let me think about this differently. I'll use a stack where each entry is either:
- A "visit" instruction: (package, required_by)
- A "post" instruction: (package,) - meaning emit this package

Actually, the standard iterative DFS post-order uses two types of stack entries. But I need to be careful about the order.

Let me think again. The recursive algorithm:

```
visit(pkg, required_by):
    if pkg in emitted: return
    if pkg not in packages: raise MissingDependency(pkg, required_by)
    if pkg in visiting: raise CycleError(...)
    visiting.add(pkg)
    for dep in packages[pkg]:
        visit(dep, pkg)
    visiting.remove(pkg)
    emitted.add(pkg)
    result.append(pkg)
```

To make this iterative, I can use a stack of frames:

```
stack = []  # each element is [pkg, dep_index, required_by]
path = []  # current DFS path for cycle detection

for target in targets:
    if target in emitted: continue
    # Start DFS from target
    # Push initial frame
    ...
```

Actually, let me use a different approach. I'll simulate the recursion with an explicit stack:

```python
def resolve(packages, targets):
    emitted = set()
    result = []
    
    for target in targets:
        if target in emitted:
            continue
        # Iterative DFS
        # Stack entries: (package, next_dep_index, required_by)
        # We also need to track the path for cycle detection
        
        # Actually, let me use a different approach
        # Stack of (package, iterator_over_deps, required_by)
        
        stack = []
        path = []  # current path for cycle detection
        visiting = set()  # packages currently in the DFS path
        
        # Push the target
        if target not in packages:
            raise MissingDependency(target, None)
        
        # Start processing
        ...
```

Hmm, let me think about this more carefully. The issue is that when I process a target, I do a full DFS. Then I move to the next target. The `emitted` set persists across targets, but the `visiting` set and `path` are per-DFS-call.

Wait, actually no. Let me re-read: "process the targets in the given order; to process a package that has not been emitted yet, first process each of its dependencies in their listed order, then emit the package. Already-emitted packages are skipped."

So it's like:
```
for target in targets:
    visit(target, None)

def visit(pkg, required_by):
    if pkg in emitted: return
    if pkg not in packages: raise MissingDependency(pkg, required_by)
    if pkg in visiting: raise CycleError(...)
    visiting.add(pkg)
    for dep in packages[pkg]:
        visit(dep, pkg)
    visiting.remove(pkg)
    emitted.add(pkg)
    result.append(pkg)
```

The `visiting` set is shared across all calls (it's the current DFS path). Since we process targets sequentially and each DFS completes before moving to the next, `visiting` will be empty at the start of each target's DFS.

Now for the iterative version:

I'll use a stack where each frame is:
- `pkg`: the package being processed
- `dep_idx`: the index of the next dependency to process
- `required_by`: who required this package (for error reporting)

And I'll maintain:
- `path`: list of packages in the current DFS path (for cycle detection)
- `visiting`: set of packages in the current DFS path (for O(1) cycle detection)

Algorithm:
```python
def resolve(packages, targets):
    emitted = set()
    result = []
    
    for target in targets:
        if target in emitted:
            continue
        
        # Check if target exists
        if target not in packages:
            raise MissingDependency(target, None)
        
        # Start iterative DFS
        # Stack frame: [pkg, dep_idx, required_by]
        stack = [[target, 0, None]]
        path = [target]
        visiting = {target}
        
        while stack:
            frame = stack[-1]
            pkg, dep_idx, required_by = frame[0], frame[1], frame[2]
            
            if dep_idx < len(packages[pkg]):
                # There's a dependency to process
                dep = packages[pkg][dep_idx]
                frame[1] = dep_idx + 1  # advance to next dep
                
                if dep in emitted:
                    continue  # skip already emitted
                
                if dep in visiting:
                    # Cycle detected
                    idx = path.index(dep)
                    cycle = path[idx:] + [dep]
                    raise CycleError(cycle)
                
                if dep not in packages:
                    raise MissingDependency(dep, pkg)
                
                # Push new frame
                stack.append([dep, 0, pkg])
                path.append(dep)
                visiting.add(dep)
            else:
                # All dependencies processed, emit this package
                stack.pop()
                path.pop()
                visiting.discard(pkg)
                emitted.add(pkg)
                result.append(pkg)
    
    return result
```

Wait, let me trace through an example to verify.

Example: `packages = {"a": ["b", "c"], "b": [], "c": []}`, `targets = ["a"]`

- target = "a", not in emitted
- "a" is in packages
- stack = [["a", 0, None]], path = ["a"], visiting = {"a"}
- Frame: pkg="a", dep_idx=0, required_by=None
  - dep_idx=0 < len(["b","c"])=2
  - dep = "b", frame becomes ["a", 1, None]
  - "b" not in emitted, not in visiting, in packages
  - Push: stack = [["a",1,None], ["b",0,"a"]], path = ["a","b"], visiting = {"a","b"}
- Frame: pkg="b", dep_idx=0, required_by="a"
  - dep_idx=0 < len([])=0? No, 0 < 0 is false
  - Pop: stack = [["a",1,None]], path = ["a"], visiting = {"a"}
  - emitted = {"b"}, result = ["b"]
- Frame: pkg="a", dep_idx=1, required_by=None
  - dep_idx=1 < len(["b","c"])=2
  - dep = "c", frame becomes ["a", 2, None]
  - "c" not in emitted, not in visiting, in packages
  - Push: stack = [["a",2,None], ["c",0,"a"]], path = ["a","c"], visiting = {"a","c"}
- Frame: pkg="c", dep_idx=0, required_by="a"
  - dep_idx=0 < len([])=0? No
  - Pop: stack = [["a",2,None]], path = ["a"], visiting = {"a"}
  - emitted = {"b","c"}, result = ["b","c"]
- Frame: pkg="a", dep_idx=2, required_by=None
  - dep_idx=2 < len(["b","c"])=2? No
  - Pop: stack = [], path = [], visiting = {}
  - emitted = {"b","c","a"}, result = ["b","c","a"]

Result: ["b", "c", "a"] ✓

Now let's check a cycle: `packages = {"a": ["b"], "b": ["c"], "c": ["a"]}`, `targets = ["a"]`

- target = "a", not in emitted
- "a" is in packages
- stack = [["a", 0, None]], path = ["a"], visiting = {"a"}
- Frame: pkg="a", dep_idx=0
  - dep = "b", frame becomes ["a", 1, None]
  - "b" not in emitted, not in visiting, in packages
  - Push: stack = [["a",1,None], ["b",0,"a"]], path = ["a","b"], visiting = {"a","b"}
- Frame: pkg="b", dep_idx=0
  - dep = "c", frame becomes ["b", 1, "a"]
  - "c" not in emitted, not in visiting, in packages
  - Push: stack = [["a",1,None], ["b",1,"a"], ["c",0,"b"]], path = ["a","b","c"], visiting = {"a","b","c"}
- Frame: pkg="c", dep_idx=0
  - dep = "a", frame becomes ["c", 1, "b"]
  - "a" not in emitted, IS in visiting!
  - idx = path.index("a") = 0
  - cycle = path[0:] + ["a"] = ["a", "b", "c", "a"]
  - Raise CycleError(["a", "b", "c", "a"])

That matches the expected format. ✓

Self-dependency: `packages = {"a": ["a"]}`, `targets = ["a"]`

- target = "a", not in emitted
- "a" is in packages
- stack = [["a", 0, None]], path = ["a"], visiting = {"a"}
- Frame: pkg="a", dep_idx=0
  - dep = "a", frame becomes ["a", 1, None]
  - "a" not in emitted, IS in visiting!
  - idx = path.index("a") = 0
  - cycle = path[0:] + ["a"] = ["a", "a"]
  - Raise CycleError(["a", "a"])

✓

Missing dependency: `packages = {"a": ["b"]}`, `targets = ["a"]`

- target = "a", not in emitted
- "a" is in packages
- stack = [["a", 0, None]], path = ["a"], visiting = {"a"}
- Frame: pkg="a", dep_idx=0
  - dep = "b", frame becomes ["a", 1, None]
  - "b" not in emitted, not in visiting
  - "b" not in packages!
  - Raise MissingDependency("b", "a")

✓

Missing target: `packages = {"a": []}`, `targets = ["x"]`

- target = "x", not in emitted
- "x" not in packages
- Raise MissingDependency("x", None)

✓

Now let me think about edge cases:

1. What if a target appears multiple times? The second time it's already emitted, so it's skipped. ✓

2. What if a dependency appears in multiple packages? It's processed once (first time), skipped the second time. ✓

3. What about the `required_by` for MissingDependency? It should be the package that lists the missing dependency. In my code, when I process a dependency `dep` of package `pkg`, the `required_by` is `pkg`. For a target, it's `None`. ✓

Wait, I need to double-check: "Raise it at the moment the depth-first walk reaches that name." So if I have `targets = ["a", "b"]` and "a" is missing, I raise immediately when processing "a". If "a" is fine but "b" is missing, I raise when processing "b". ✓

Let me also think about whether the `visiting` set and `path` should be reset between targets. Since each DFS completes fully before the next target starts (the stack becomes empty), `visiting` will be empty and `path` will be empty at the start of each new target's DFS. So I can either reset them or let them naturally be empty. In my implementation, I create them fresh for each target, which is fine.

Actually wait - I'm creating `stack`, `path`, `visiting` inside the for loop for each target. That's correct because each target starts a fresh DFS.

But wait, what if a target's DFS encounters a package that was already visited in a previous target's DFS? That's handled by the `emitted` check - if it's in `emitted`, we skip it. And since the previous DFS completed, it would be in `emitted` but not in `visiting`. ✓

Let me also consider: what if a target is in `packages` but one of its dependencies is not? The MissingDependency should have `required_by` set to the target (or the intermediate package). Let me trace:

`packages = {"a": ["b", "c"], "c": []}`, `targets = ["a"]`

- target = "a"
- stack = [["a", 0, None]], path = ["a"], visiting = {"a"}
- Frame: pkg="a", dep_idx=0
  - dep = "b"
  - "b" not in emitted, not in visiting
  - "b" not in packages!
  - Raise MissingDependency("b", "a")

✓ The `required_by` is "a" because "a" lists "b" as a dependency.

Now, one more consideration: the problem says "Raise it at the moment the depth-first walk reaches that name." This means I should check for missing dependency at the point I encounter it in the DFS, not before starting. My implementation does this correctly.

Let me also make sure the `MissingDependency` and `CycleError` classes are properly defined:

```python
class MissingDependency(Exception):
    def __init__(self, package: str, required_by: str | None):
        self.package = package
        self.required_by = required_by
        super().__init__(f"Missing dependency: {package}" + (f" (required by {required_by})" if required_by else ""))

class CycleError(Exception):
    def __init__(self, cycle: list[str]):
        self.cycle = cycle
        super().__init__(f"Dependency cycle: {' -> '.join(cycle)}")
```

Now let me also think about performance. The problem says chains can be 100,000 deep. My iterative approach handles this fine since I'm using an explicit stack. The `path.index(dep)` call is O(n) in the worst case, but that only happens when there's a cycle, so it's fine.

Actually, I could optimize cycle detection by using a dict that maps package -> index in path, but for correctness and simplicity, `path.index()` is fine since it only triggers on error.

Wait, actually for 100,000 deep chains, `path.index()` could be slow if there's a cycle at the very end. But since it's an error case, it should be acceptable. Alternatively, I could maintain a dict `path_index = {pkg: i}` for O(1) lookup. Let me do that for robustness.

Actually, let me just use a dict for the path index to be safe:

```python
path = []
path_index = {}  # pkg -> index in path
```

When pushing: `path.append(dep); path_index[dep] = len(path) - 1`
When popping: `path.pop(); del path_index[pkg]`
Cycle detection: `idx = path_index[dep]; cycle = path[idx:] + [dep]`

This is O(1) for the lookup.

Let me finalize the code:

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

        # Iterative DFS post-order
        # Stack frame: [pkg, next_dep_idx, required_by]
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
                # All deps processed, emit
                stack.pop()
                path.pop()
                del path_index[pkg]
                visiting.discard(pkg)
                emitted.add(pkg)
                result.append(pkg)

    return result
```

Let me trace through one more example to make sure the order is correct:

`packages = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}`, `targets = ["a"]`

Expected: d, b, c, a (d first since it's a dep of both b and c, b before c since b is listed first)

- target = "a"
- stack = [["a", 0, None]], path = ["a"], visiting = {"a"}
- Frame: a, dep_idx=0
  - dep = "b", not emitted, not visiting, in packages
  - Push: stack = [["a",1,None], ["b",0,"a"]], path = ["a","b"], visiting = {"a","b"}
- Frame: b, dep_idx=0
  - dep = "d", not emitted, not visiting, in packages
  - Push: stack = [["a",1,None], ["b",1,"a"], ["d",0,"b"]], path = ["a","b","d"], visiting = {"a","b","d"}
- Frame: d, dep_idx=0
  - deps = [], dep_idx=0, 0 < 0? No
  - Pop: stack = [["a",1,None], ["b",1,"a"]], path = ["a","b"], visiting = {"a","b"}
  - emitted = {"d"}, result = ["d"]
- Frame: b, dep_idx=1
  - deps = ["d"], dep_idx=1, 1 < 1? No
  - Pop: stack = [["a",1,None]], path = ["a"], visiting = {"a"}
  - emitted = {"d","b"}, result = ["d","b"]
- Frame: a, dep_idx=1
  - dep = "c", not emitted, not visiting, in packages
  - Push: stack = [["a",2,None], ["c",0,"a"]], path = ["a","c"], visiting = {"a","c"}
- Frame: c, dep_idx=0
  - dep = "d", IS in emitted! Skip.
- Frame: c, dep_idx=1
  - deps = ["d"], dep_idx=1, 1 < 1? No
  - Pop: stack = [["a",2,None]], path = ["a"], visiting = {"a"}
  - emitted = {"d","b","c"}, result = ["d","b","c"]
- Frame: a, dep_idx=2
  - deps = ["b","c"], dep_idx=2, 2 < 2? No
  - Pop: stack = [], path = [], visiting = {}
  - emitted = {"d","b","c","a"}, result = ["d","b","c","a"]

Result: ["d", "b", "c", "a"] ✓

Now let me think about another edge case. What if a target depends on another target?

`packages = {"a": ["b"], "b": []}`, `targets = ["a", "b"]`

- target = "a"
  - DFS: b first (dep of a), then a
  - result = ["b", "a"], emitted = {"b", "a"}
- target = "b"
  - "b" in emitted, skip

Result: ["b", "a"] ✓

What about `targets = ["b", "a"]`?

- target = "b"
  - DFS: b (no deps)
  - result = ["b"], emitted = {"b"}
- target = "a"
  - DFS: dep "b" is emitted, skip. Then emit "a".
  - result = ["b", "a"], emitted = {"b", "a"}

Result: ["b", "a"] ✓

I think the solution is correct. Let me also make sure the type hints are correct and the code is clean.

One thing I want to double-check: the problem says `required_by` is `str | None`. In Python, this is the union type. I should use `Optional[str]` or `str | None` (Python 3.10+). Since the problem uses `str | None` in the signature, I'll use that.

Let me write the final version.