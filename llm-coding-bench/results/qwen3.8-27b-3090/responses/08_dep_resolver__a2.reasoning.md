Let me analyze the requirements carefully:

1. **`MissingDependency`** exception with `package` and `required_by` attributes.
2. **`CycleError`** exception with `cycle` attribute.
3. **`resolve(packages, targets)`** function that:
   - Returns install order (dependencies before dependents)
   - Only includes packages needed by targets
   - Uses DFS post-order: process targets in given order, for each unemitted package, process its deps in listed order, then emit the package
   - Skips already-emitted packages
   - Raises `MissingDependency` when a name isn't in `packages` (at the moment DFS reaches it)
   - Raises `CycleError` when a cycle is detected (at the moment DFS finds it)
   - Must handle 100,000 deep chains without RecursionError (so iterative DFS)

Let me think about the iterative DFS implementation:

The algorithm is:
- For each target in order:
  - If already emitted, skip
  - Otherwise, do DFS post-order starting from that target

DFS post-order iteratively:
- We need to track:
  - `emitted`: set of packages already emitted (in the result)
  - `in_stack`: set of packages currently in the DFS stack (for cycle detection)
  - The current path (for cycle reporting)

Let me think about the iterative DFS more carefully.

For a single target, the DFS post-order is:
1. Start at target
2. For each dependency in order:
   - If already emitted, skip
   - If in current stack, cycle detected
   - If not in packages, MissingDependency
   - Otherwise, recurse into it
3. Emit the package

Iterative version using a stack:

I'll use a stack of (package, index_of_next_dep_to_process). When index reaches len(deps), we emit the package.

Wait, but I also need to track the "current path" for cycle detection. Let me think...

Actually, let me reconsider. The iterative DFS with a stack:

```
stack = [(target, 0)]  # (package, next_dep_index)
path = [target]  # current DFS path
in_stack = {target}
```

When we pop a frame:
- If next_dep_index < len(deps):
  - dep = deps[next_dep_index]
  - Push back (package, next_dep_index + 1)
  - If dep in emitted: skip (don't push)
  - If dep in in_stack: cycle! The cycle is path[path.index(dep):] + [dep]
  - If dep not in packages: MissingDependency(dep, package)
  - Else: push (dep, 0), add to in_stack, add to path
- Else (all deps processed):
  - Emit package
  - Remove from in_stack, remove from path

Wait, but the "path" needs to be the current DFS chain. When we backtrack, we need to remove from path. Let me think about this more carefully.

Actually, the stack approach:
- Stack contains frames: (package, next_dep_index)
- `in_stack` is a set of packages currently being processed (in the current DFS path)
- `path` is a list representing the current DFS path (for cycle reporting)

When we process a frame (pkg, idx):
- If idx < len(packages[pkg]):
  - dep = packages[pkg][idx]
  - Push (pkg, idx + 1) back onto stack
  - If dep in emitted: continue (skip)
  - If dep in in_stack: 
    - cycle = path[path.index(dep):] + [dep]
    - raise CycleError(cycle)
  - If dep not in packages:
    - raise MissingDependency(dep, pkg)
  - Push (dep, 0) onto stack
  - Add dep to in_stack
  - Append dep to path
- Else (idx == len(packages[pkg])):
  - Emit pkg (append to result)
  - Add pkg to emitted
  - Remove pkg from in_stack
  - Remove pkg from path (should be the last element)

Wait, but when we skip a dep (already emitted), we don't push it. So the path stays the same. That's correct.

Let me trace through an example:
- packages = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}
- targets = ["a"]

Stack: [("a", 0)]
in_stack: {"a"}
path: ["a"]

Process ("a", 0): dep = "b"
Push ("a", 1)
"b" not in emitted, not in in_stack, in packages
Push ("b", 0)
in_stack: {"a", "b"}
path: ["a", "b"]

Process ("b", 0): dep = "d"
Push ("b", 1)
"d" not in emitted, not in in_stack, in packages
Push ("d", 0)
in_stack: {"a", "b", "d"}
path: ["a", "b", "d"]

Process ("d", 0): idx == len([]) == 0, so emit "d"
result: ["d"]
emitted: {"d"}
in_stack: {"a", "b"}
path: ["a", "b"]

Process ("b", 1): idx == len(["d"]) == 1, so emit "b"
result: ["d", "b"]
emitted: {"d", "b"}
in_stack: {"a"}
path: ["a"]

Process ("a", 1): dep = "c"
Push ("a", 2)
"c" not in emitted, not in in_stack, in packages
Push ("c", 0)
in_stack: {"a", "c"}
path: ["a", "c"]

Process ("c", 0): dep = "d"
Push ("c", 1)
"d" in emitted, skip

Process ("c", 1): idx == len(["d"]) == 1, so emit "c"
result: ["d", "b", "c"]
emitted: {"d", "b", "c"}
in_stack: {"a"}
path: ["a"]

Process ("a", 2): idx == len(["b", "c"]) == 2, so emit "a"
result: ["d", "b", "c", "a"]
emitted: {"d", "b", "c", "a"}

That looks correct!

Now for cycle detection:
- packages = {"a": ["b"], "b": ["c"], "c": ["a"]}
- targets = ["a"]

Stack: [("a", 0)]
in_stack: {"a"}
path: ["a"]

Process ("a", 0): dep = "b"
Push ("a", 1)
"b" not in emitted, not in in_stack, in packages
Push ("b", 0)
in_stack: {"a", "b"}
path: ["a", "b"]

Process ("b", 0): dep = "c"
Push ("b", 1)
"c" not in emitted, not in in_stack, in packages
Push ("c", 0)
in_stack: {"a", "b", "c"}
path: ["a", "b", "c"]

Process ("c", 0): dep = "a"
Push ("c", 1)
"a" in in_stack!
cycle = path[path.index("a"):] + ["a"] = ["a", "b", "c"] + ["a"] = ["a", "b", "c", "a"]
raise CycleError(["a", "b", "c", "a"])

That matches the expected format.

For self-dependency:
- packages = {"a": ["a"]}
- targets = ["a"]

Stack: [("a", 0)]
in_stack: {"a"}
path: ["a"]

Process ("a", 0): dep = "a"
Push ("a", 1)
"a" in in_stack!
cycle = path[path.index("a"):] + ["a"] = ["a"] + ["a"] = ["a", "a"]
raise CycleError(["a", "a"])

That matches the expected format.

Now for MissingDependency:
- packages = {"a": ["b"]}
- targets = ["a"]
- "b" is not in packages

Stack: [("a", 0)]
in_stack: {"a"}
path: ["a"]

Process ("a", 0): dep = "b"
Push ("a", 1)
"b" not in emitted, not in in_stack
"b" not in packages!
raise MissingDependency("b", "a")

For a target that's not in packages:
- packages = {"a": []}
- targets = ["x"]

We need to check: "x" not in packages → MissingDependency("x", None)

So before starting the DFS for a target, we check if it's in packages.

Wait, actually re-reading the spec: "A name that is not a key of packages (a target, or a dependency) raises MissingDependency(name, required_by), where required_by is the package that lists it, or None if it is a target."

So for targets, we check before starting. For dependencies, we check when we encounter them.

Let me also think about the order of checks. When we encounter a dep:
1. If dep in emitted → skip
2. If dep in in_stack → cycle
3. If dep not in packages → MissingDependency
4. Otherwise → push and continue

Wait, should the check for "not in packages" come before or after the cycle check? If a package is not in `packages`, it can't be in `in_stack` (since we only add packages that are in `packages` to `in_stack`). So the order between 2 and 3 doesn't matter for correctness. But let me think...

Actually, if dep is not in packages, it can't be in in_stack (we only add valid packages to in_stack). And it can't be in emitted (we only emit valid packages). So the order is:
1. If dep in emitted → skip
2. If dep not in packages → MissingDependency
3. If dep in in_stack → cycle
4. Otherwise → push

Wait, but what if dep is in in_stack AND not in packages? That can't happen because we only add to in_stack after checking it's in packages.

Actually, let me reconsider. The spec says "Raise it at the moment the depth-first walk reaches that name." So the check should happen when we first encounter the name. Let me think about what order makes sense:

If a dep is not in packages, we raise MissingDependency immediately.
If a dep is in in_stack, we raise CycleError.
If a dep is in emitted, we skip.

The order between these checks: I think it's most natural to check:
1. emitted (skip)
2. in_stack (cycle)
3. not in packages (missing)

But actually, if it's not in packages, it can't be in in_stack or emitted. So the order between 2 and 3 doesn't matter. Let me just go with:
1. If dep in emitted → skip
2. If dep not in packages → MissingDependency(dep, pkg)
3. If dep in in_stack → CycleError
4. Push and continue

Hmm, but wait. What if a package IS in packages but also in in_stack? That's the cycle case. What if it's NOT in packages? That's the missing case. These are mutually exclusive (a name is either a key or not). So the order between 2 and 3 truly doesn't matter.

Let me go with:
1. If dep in emitted → skip
2. If dep in in_stack → CycleError
3. If dep not in packages → MissingDependency
4. Push

This feels more natural (check cycle first, then missing).

Actually wait, I need to re-examine. If dep is not in packages, it CAN'T be in in_stack (since we only add valid packages). So checking in_stack first is fine - it will never be true for a missing package. And if dep IS in packages, it might be in in_stack (cycle) or not. So the order is safe either way.

Let me go with:
1. If dep in emitted → skip
2. If dep not in packages → MissingDependency(dep, pkg)
3. If dep in in_stack → CycleError
4. Push

This way we check for missing first (which is a "hard" error that means the package doesn't exist), then cycle.

Actually, I realize I should think about this more carefully. The spec says "Raise it at the moment the depth-first walk reaches that name." This suggests that when we encounter a name, we check it. The natural order would be:
- Is it already emitted? Skip.
- Is it a valid package? If not, MissingDependency.
- Is it in the current stack? If yes, CycleError.
- Otherwise, proceed.

Let me go with this order.

Now, for the target check: before starting DFS for a target, check if it's in packages. If not, raise MissingDependency(target, None).

But wait, what if the target is already emitted? Then we skip it. So:
- For each target:
  - If target in emitted: skip
  - If target not in packages: MissingDependency(target, None)
  - Otherwise: start DFS

Let me code this up:

```python
class MissingDependency(Exception):
    def __init__(self, package: str, required_by: str | None):
        self.package = package
        self.required_by = required_by
        super().__init__(f"Missing dependency: {package}" + (f" (required by {required_by})" if required_by else ""))

class CycleError(Exception):
    def __init__(self, cycle: list[str]):
        self.cycle = cycle
        super().__init__(f"Cycle detected: {' -> '.join(cycle)}")

def resolve(packages: dict[str, list[str]], targets: list[str]) -> list[str]:
    result = []
    emitted = set()
    
    for target in targets:
        if target in emitted:
            continue
        if target not in packages:
            raise MissingDependency(target, None)
        
        # Iterative DFS post-order
        stack = [(target, 0)]
        in_stack = {target}
        path = [target]
        
        while stack:
            pkg, idx = stack[-1]
            deps = packages[pkg]
            
            if idx < len(deps):
                # Process next dependency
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
                # All deps processed, emit this package
                stack.pop()
                in_stack.discard(pkg)
                path.pop()
                result.append(pkg)
                emitted.add(pkg)
    
    return result
```

Wait, I need to double-check the path management. When we pop from the stack (emit a package), the package should be the last element of `path`. Let me verify:

- We push (dep, 0) and append dep to path.
- When we emit pkg, we pop from stack and pop from path.
- Since we always push to path when we push to stack, and pop from path when we pop from stack, the last element of path should always be the top of the stack.

Yes, that's correct.

Let me also verify the cycle detection with the path:
- path represents the current DFS chain from root to current node.
- If we encounter `dep` which is in `in_stack`, then `dep` is somewhere in `path`.
- `path[path.index(dep):]` gives us the path from `dep` to the current node.
- Adding `[dep]` at the end gives us the cycle.

Example: path = ["a", "b", "c"], dep = "a"
cycle = path[0:] + ["a"] = ["a", "b", "c", "a"] ✓

Example: path = ["a"], dep = "a"
cycle = path[0:] + ["a"] = ["a", "a"] ✓

Looks good!

Now let me think about edge cases:
- Empty targets: return []
- Target with no deps: emit it
- Multiple targets sharing deps: deps emitted only once
- 100,000 deep chain: iterative, so no RecursionError

I think the solution is correct. Let me also make sure the `path.index(dep)` is efficient enough. For 100,000 deep chains, `list.index` is O(n) in the worst case. But this only happens when there's a cycle, so it's fine (we're raising an exception anyway).

Actually wait, I want to double-check one thing. The spec says "process the targets in the given order; to process a package that has not been emitted yet, first process each of its dependencies in their listed order, then emit the package."

This is exactly what my algorithm does. For each target (in order), if not emitted, do DFS post-order.

Let me also think about whether `in_stack` should be per-target or global. Since we're doing DFS for one target at a time, and we clear the stack between targets, `in_stack` should be per-target (local to each target's DFS). My implementation does this correctly since `in_stack` is created fresh for each target.

Wait, but what about this case:
- packages = {"a": ["b"], "b": []}
- targets = ["a", "b"]

Processing "a":
- DFS: emit "b", then emit "a"
- result: ["b", "a"], emitted: {"b", "a"}

Processing "b":
- "b" in emitted → skip

Result: ["b", "a"] ✓

Another case:
- packages = {"a": ["c"], "b": ["c"], "c": []}
- targets = ["a", "b"]

Processing "a":
- DFS: emit "c", then emit "a"
- result: ["c", "a"], emitted: {"c", "a"}

Processing "b":
- DFS: dep "c" is in emitted, skip. Emit "b".
- result: ["c", "a", "b"], emitted: {"c", "a", "b"}

Result: ["c", "a", "b"] ✓

I'm satisfied the solution is correct. Let me write the final version.

One more thought: should I use `path.pop()` or `path.remove(pkg)`? Since I've verified that the last element of path is always the top of the stack, `path.pop()` is correct and O(1).

Let me finalize the code.