Let me analyze the requirements carefully:

1. **MissingDependency** exception: stores `package` and `required_by` as attributes.
2. **CycleError** exception: stores `cycle` as attribute.
3. **resolve** function:
   - Takes `packages` (dict mapping package name to list of dependencies) and `targets` (list of package names).
   - Returns install order (depth-first post-order).
   - Only includes packages needed by targets.
   - Each package appears exactly once.
   - Every package comes after all its dependencies.
   - Order: process targets in given order; for each unemitted package, process its dependencies in listed order first, then emit the package. Already-emitted packages are skipped.

4. **Errors**:
   - MissingDependency: raised when a name is not a key in `packages`. `required_by` is the package that lists it, or `None` if it's a target. Raised at the moment the DFS walk reaches that name.
   - CycleError: raised when a cycle is detected. The cycle is the path in the current DFS chain from the first occurrence of the repeated package to the repeated package again. E.g., `["b", "c", "d", "b"]`. Self-dependency gives `["a", "a"]`.

5. **No recursion** - must handle 100,000 deep chains without RecursionError. So I need an iterative DFS.

Let me think about the iterative DFS approach:

The algorithm is:
- For each target in order:
  - If target is not in packages, raise MissingDependency(target, None)
  - Process the target (if not already emitted)
- To process a package:
  - If already emitted, skip
  - If currently being processed (in the current DFS stack), we have a cycle
  - Otherwise, process each dependency in order, then emit the package

For iterative DFS with post-order, I need to simulate the recursion stack.

Let me think about this more carefully. The DFS is:
- process(package, required_by):
  - if package not in packages: raise MissingDependency(package, required_by)
  - if package in emitted: return
  - if package in current_stack: raise CycleError(cycle)
  - add package to current_stack
  - for dep in packages[package]:
    - process(dep, package)
  - remove package from current_stack
  - emit package

Wait, but the "required_by" for MissingDependency - when we're processing a target, required_by is None. When we're processing a dependency of package X, required_by is X.

Let me think about the iterative version:

I'll use an explicit stack. The stack will contain frames that represent "what to do next".

Actually, let me think of it differently. I'll use a stack where each entry is either:
- A "visit" node: (package, required_by, index_of_next_dep_to_process)
- An "emit" node: (package,)

Wait, let me think more carefully.

The recursive algorithm:
```
def process(pkg, required_by):
    if pkg not in packages:
        raise MissingDependency(pkg, required_by)
    if pkg in emitted:
        return
    if pkg in current_stack:
        # find cycle
        raise CycleError(cycle)
    current_stack.append(pkg)
    for dep in packages[pkg]:
        process(dep, pkg)
    current_stack.remove(pkg)
    emitted.add(pkg)
    result.append(pkg)
```

For the iterative version, I need to simulate this. Let me use a stack of "frames":

Each frame represents a package being processed. It has:
- the package name
- the required_by
- the index of the next dependency to process

The algorithm:
1. For each target in targets:
   - Push a frame for the target (required_by=None)
   - Process the stack until empty (or until we've handled this target)

Wait, actually I need to be more careful. Let me re-read the spec:

"process the targets in the given order; to process a package that has not been emitted yet, first process each of its dependencies in their listed order, then emit the package. Already-emitted packages are skipped."

So the algorithm is:
```
for target in targets:
    process(target, None)
```

And process is the DFS described above.

For the iterative version, I'll use a stack. Let me think about what the stack looks like.

When I "enter" a package, I need to:
1. Check if it's missing → raise
2. Check if already emitted → skip (don't push anything)
3. Check if in current stack → cycle → raise
4. Add to current stack
5. Process dependencies one by one
6. After all deps done, emit the package

So the stack frame needs to track: package name, required_by, next dependency index.

Let me design the iterative algorithm:

```python
def resolve(packages, targets):
    result = []
    emitted = set()
    in_stack = {}  # package -> index in stack (for cycle detection)
    stack = []  # list of [package, required_by, next_dep_index]
    
    for target in targets:
        # Start processing this target
        # We need to push it and process until done
        # But we need to handle the case where target is already emitted
        
        # Push the target frame
        # Actually, let me think of it as: we push the target, then process the stack
        # until the target is either emitted or we hit an error
        
        # Hmm, this is tricky because the stack might already have things on it
        # from a previous target... no wait, after processing a target, the stack should be empty.
        
        # Actually no - after processing target1, the stack is empty (all deps resolved).
        # Then we start target2.
        
        # Let me just push the target and process until stack is empty.
        
        # But wait - what if target is already emitted? Then we skip it.
        # What if target is not in packages? Raise MissingDependency.
        
        # Let me restructure:
        
        # Push target onto stack
        # Process stack until empty
        
        # Actually, I think the cleanest way is:
        # For each target, push it and drain the stack.
        
        # But I need to handle the "already emitted" check at push time.
        
        # Let me use a different approach:
        # The stack contains frames. Each frame is [pkg, required_by, dep_index].
        # When we pop a frame and dep_index == len(deps), we emit.
        # When dep_index < len(deps), we push the next dep and increment dep_index.
        
        # Wait, that's not quite right either. Let me think again.
        
        # Frame: [pkg, required_by, dep_index]
        # - dep_index is the index of the NEXT dependency to process
        # - When we first push a frame, dep_index = 0
        # - When we process: look at stack top
        #   - if dep_index < len(packages[pkg]): 
        #     - push packages[pkg][dep_index] as new frame (with required_by = pkg)
        #     - increment dep_index
        #   - else:
        #     - pop frame, emit pkg
        
        # But I also need to check for missing deps and cycles at the right time.
        
        # Let me reconsider. The "check" happens when we first encounter a package (before processing its deps).
        
        # So the flow for a frame is:
        # 1. First time we see it (dep_index == 0 and it's newly pushed):
        #    - Check if in packages → if not, raise MissingDependency
        #    - Check if in emitted → if yes, skip (don't process deps)
        #    - Check if in current_stack → if yes, raise CycleError
        #    - Add to current_stack
        # 2. Then process deps one by one
        # 3. After all deps, remove from current_stack, emit
        
        # Hmm, but with the iterative approach, "first time" is when we push it.
        # Let me restructure:
        
        # When pushing a new frame:
        #   - Check if pkg is in packages → if not, raise MissingDependency(pkg, required_by)
        #   - Check if pkg is in emitted → if yes, don't push (skip)
        #   - Check if pkg is in current_stack → if yes, raise CycleError
        #   - Add pkg to current_stack
        #   - Push frame [pkg, required_by, 0]
        
        # When processing top of stack:
        #   - If dep_index < len(packages[pkg]):
        #     - next_dep = packages[pkg][dep_index]
        #     - Increment dep_index
        #     - Try to push next_dep (with the checks above)
        #   - Else:
        #     - Pop frame
        #     - Remove pkg from current_stack
        #     - Emit pkg (add to emitted, append to result)
        
        # This should work! Let me code it up.
```

Wait, there's a subtlety with cycle detection. The cycle should be "the path in the current depth-first chain from the first occurrence of the repeated package to the repeated package again."

So if the stack (current_stack) is [a, b, c, d] and we're trying to process 'b' again, the cycle is [b, c, d, b].

So I need to find 'b' in current_stack, and the cycle is current_stack[index_of_b:] + [b].

Let me also think about the "required_by" for MissingDependency. When we're processing target 'x' and 'x' is not in packages, required_by is None. When we're processing dependency 'y' of package 'x' and 'y' is not in packages, required_by is 'x'.

In my iterative approach, when I push a frame, I know the required_by. So that works.

Let me also consider: what if a target appears multiple times in the targets list? The spec says "Already-emitted packages are skipped." So the second occurrence would be skipped.

What if a target is not in packages? "A name that is not a key of packages (a target, or a dependency) raises MissingDependency(name, required_by), where required_by is the package that lists it, or None if it is a target."

So for a target, required_by is None. For a dependency, required_by is the package that lists it.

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
    current_stack = []  # list of package names in current DFS path
    stack = []  # list of [pkg, required_by, dep_index]
    
    for target in targets:
        # Push the target
        _push(target, None, packages, emitted, current_stack, stack)
        
        # Process until stack is empty
        while stack:
            frame = stack[-1]
            pkg = frame[0]
            deps = packages[pkg]
            
            if frame[2] < len(deps):
                # Process next dependency
                next_dep = deps[frame[2]]
                frame[2] += 1
                _push(next_dep, pkg, packages, emitted, current_stack, stack)
            else:
                # All deps processed, emit
                stack.pop()
                current_stack.remove(pkg)
                emitted.add(pkg)
                result.append(pkg)
    
    return result

def _push(pkg, required_by, packages, emitted, current_stack, stack):
    if pkg not in packages:
        raise MissingDependency(pkg, required_by)
    if pkg in emitted:
        return
    if pkg in current_stack:
        # Find cycle
        idx = current_stack.index(pkg)
        cycle = current_stack[idx:] + [pkg]
        raise CycleError(cycle)
    current_stack.append(pkg)
    stack.append([pkg, required_by, 0])
```

Wait, there's an issue. When I call `_push` for a target, and it's not in packages, I raise MissingDependency with required_by=None. Good.

When I call `_push` for a dependency, and it's not in packages, I raise MissingDependency with required_by=pkg. Good.

But wait - what if the target IS in packages but one of its dependencies is not? The dependency check happens when we try to push the dependency. At that point, required_by is the parent package. Good.

Let me trace through an example:
- packages = {"a": ["b", "c"], "b": [], "c": ["d"], "d": []}
- targets = ["a"]

1. Push "a" (required_by=None): "a" is in packages, not emitted, not in current_stack. current_stack = ["a"], stack = [["a", None, 0]]
2. Top of stack: "a", dep_index=0, deps=["b","c"]. 0 < 2, so next_dep="b", dep_index becomes 1.
   Push "b" (required_by="a"): "b" is in packages, not emitted, not in current_stack. current_stack = ["a", "b"], stack = [["a", None, 1], ["b", "a", 0]]
3. Top of stack: "b", dep_index=0, deps=[]. 0 < 0 is false. Pop "b", remove from current_stack. current_stack = ["a"]. emitted = {"b"}. result = ["b"].
4. Top of stack: "a", dep_index=1, deps=["b","c"]. 1 < 2, so next_dep="c", dep_index becomes 2.
   Push "c" (required_by="a"): "c" is in packages, not emitted, not in current_stack. current_stack = ["a", "c"], stack = [["a", None, 2], ["c", "a", 0]]
5. Top of stack: "c", dep_index=0, deps=["d"]. 0 < 1, so next_dep="d", dep_index becomes 1.
   Push "d" (required_by="c"): "d" is in packages, not emitted, not in current_stack. current_stack = ["a", "c", "d"], stack = [["a", None, 2], ["c", "a", 1], ["d", "c", 0]]
6. Top of stack: "d", dep_index=0, deps=[]. 0 < 0 is false. Pop "d", remove from current_stack. current_stack = ["a", "c"]. emitted = {"b", "d"}. result = ["b", "d"].
7. Top of stack: "c", dep_index=1, deps=["d"]. 1 < 1 is false. Pop "c", remove from current_stack. current_stack = ["a"]. emitted = {"b", "d", "c"}. result = ["b", "d", "c"].
8. Top of stack: "a", dep_index=2, deps=["b","c"]. 2 < 2 is false. Pop "a", remove from current_stack. current_stack = []. emitted = {"b", "d", "c", "a"}. result = ["b", "d", "c", "a"].

Result: ["b", "d", "c", "a"]. That looks correct!

Now let me trace a cycle:
- packages = {"a": ["b"], "b": ["c"], "c": ["b"]}
- targets = ["a"]

1. Push "a": current_stack = ["a"], stack = [["a", None, 0]]
2. Top: "a", dep 0, deps=["b"]. Push "b" (req="a"): current_stack = ["a", "b"], stack = [["a", None, 1], ["b", "a", 0]]
3. Top: "b", dep 0, deps=["c"]. Push "c" (req="b"): current_stack = ["a", "b", "c"], stack = [["a", None, 1], ["b", "a", 1], ["c", "b", 0]]
4. Top: "c", dep 0, deps=["b"]. Try to push "b" (req="c"): "b" is in packages, not emitted, but IS in current_stack! 
   idx = current_stack.index("b") = 1
   cycle = current_stack[1:] + ["b"] = ["b", "c", "b"]
   Raise CycleError(["b", "c", "b"])

That matches the expected format!

Self-dependency:
- packages = {"a": ["a"]}
- targets = ["a"]

1. Push "a": current_stack = ["a"], stack = [["a", None, 0]]
2. Top: "a", dep 0, deps=["a"]. Try to push "a" (req="a"): "a" is in packages, not emitted, but IS in current_stack!
   idx = current_stack.index("a") = 0
   cycle = current_stack[0:] + ["a"] = ["a", "a"]
   Raise CycleError(["a", "a"])

That matches the spec!

Now let me think about the `current_stack.remove(pkg)` call. This is O(n) where n is the length of current_stack. For 100,000 deep chains, this could be O(n²) in the worst case. But the spec says it must not crash with RecursionError, not that it must be O(n). Let me check if there's a better way.

Actually, I could use a dict for current_stack to track membership, and a list for the order. Let me use:
- `in_stack` = set() for O(1) membership check
- `stack_order` = list for the order (to extract the cycle)

But I still need to find the index in the list for cycle extraction. That's O(n) but only happens once (when we raise the error). So it's fine.

Actually, `current_stack.remove(pkg)` is O(n) and happens for every package. For 100,000 packages, that's 100,000 * 100,000 / 2 = 5 * 10^9 operations in the worst case. That might be too slow.

Let me use a different approach: instead of a list, I'll use a dict that maps package -> position in the stack. But I still need the ordered list for cycle extraction.

Actually, let me think about this differently. I can use:
- `in_stack` = set() for O(1) membership
- `stack_order` = list for cycle extraction (only accessed on error)

For removal, I just do `in_stack.discard(pkg)` and `stack_order.pop()` (since we always remove the last element... wait, no. We remove the top of the DFS stack, which is the last element added to current_stack. Yes! Because we add to current_stack when we push, and we remove when we pop. And we always pop the most recently added one. So `stack_order.pop()` works!

Wait, is that true? Let me re-check. When we push a package, we add it to current_stack. When we finish processing it (all deps done), we remove it. The DFS ensures that we always finish the most recently started package first (LIFO). So yes, the removal is always from the end of current_stack.

So I can use:
- `in_stack` = set() for O(1) membership check
- `stack_order` = list, and I use `.pop()` for removal (O(1))
- For cycle extraction, I find the index in `stack_order` (O(n) but only on error)

Let me revise:

```python
def resolve(packages: dict[str, list[str]], targets: list[str]) -> list[str]:
    result = []
    emitted = set()
    in_stack = set()
    stack_order = []  # ordered list of packages in current DFS path
    stack = []  # list of [pkg, required_by, dep_index]
    
    for target in targets:
        # Push the target
        if target not in packages:
            raise MissingDependency(target, None)
        if target not in emitted:
            if target in in_stack:
                idx = stack_order.index(target)
                cycle = stack_order[idx:] + [target]
                raise CycleError(cycle)
            in_stack.add(target)
            stack_order.append(target)
            stack.append([target, None, 0])
        
        # Process until stack is empty
        while stack:
            frame = stack[-1]
            pkg = frame[0]
            deps = packages[pkg]
            
            if frame[2] < len(deps):
                next_dep = deps[frame[2]]
                frame[2] += 1
                # Push next_dep
                if next_dep not in packages:
                    raise MissingDependency(next_dep, pkg)
                if next_dep not in emitted:
                    if next_dep in in_stack:
                        idx = stack_order.index(next_dep)
                        cycle = stack_order[idx:] + [next_dep]
                        raise CycleError(cycle)
                    in_stack.add(next_dep)
                    stack_order.append(next_dep)
                    stack.append([next_dep, pkg, 0])
            else:
                # All deps processed, emit
                stack.pop()
                in_stack.discard(pkg)
                stack_order.pop()
                emitted.add(pkg)
                result.append(pkg)
    
    return result
```

This looks good. Let me verify the complexity:
- Each package is pushed and popped at most once (if not already emitted).
- Each dependency is checked at most once per parent.
- The `stack_order.index()` call is O(n) but only happens on error.
- No recursion, so no RecursionError.

Wait, I realize there might be an issue. When I check `if target not in emitted` for the initial target push, and the target IS in emitted, I just skip it. But I also need to make sure I don't push it. Let me re-read my code... yes, if target is in emitted, I don't push it and the while loop doesn't execute (stack is empty or has previous items... wait, no, after processing the previous target, the stack should be empty).

Actually wait, after processing target1, the stack is empty. Then for target2, if it's already emitted, I skip it. The while loop condition `while stack` would be false (stack is empty), so we move to the next target. Good.

But what if target2 is NOT emitted and NOT in packages? I raise MissingDependency. Good.

What if target2 is not emitted, is in packages, and is in in_stack? That can't happen because after processing target1, in_stack should be empty (all packages were popped). So this case can't actually occur for targets. But it could occur for dependencies.

Hmm wait, actually can it happen? If target1 = "a" and target2 = "b", and "a" depends on "b" and "b" depends on "a"... Let's trace:
- Push "a": in_stack = {"a"}, stack_order = ["a"], stack = [["a", None, 0]]
- Process "a": dep is "b". Push "b": in_stack = {"a", "b"}, stack_order = ["a", "b"], stack = [["a", None, 1], ["b", "a", 0]]
- Process "b": dep is "a". "a" is in in_stack! Cycle: stack_order.index("a") = 0, cycle = ["a", "b", "a"]. Raise CycleError.

Good, that's correct.

Now, what about this case: targets = ["a", "b"], packages = {"a": ["b"], "b": []}
- Push "a": in_stack = {"a"}, stack_order = ["a"], stack = [["a", None, 0]]
- Process "a": dep is "b". Push "b": in_stack = {"a", "b"}, stack_order = ["a", "b"], stack = [["a", None, 1], ["b", "a", 0]]
- Process "b": no deps. Pop "b". in_stack = {"a"}, stack_order = ["a"], emitted = {"b"}, result = ["b"]
- Process "a": no more deps. Pop "a". in_stack = {}, stack_order = [], emitted = {"b", "a"}, result = ["b", "a"]
- Stack is empty. Move to target "b".
- "b" is in emitted. Skip.
- Result: ["b", "a"]. Correct!

Let me also think about edge cases:
- Empty targets: return [].
- Target with no dependencies: just emit it.
- Diamond dependency: a -> b, c; b -> d; c -> d. Should emit d only once.

Let me trace the diamond:
- packages = {"a": ["b", "c"], "b": ["d"], "c": ["d"], "d": []}
- targets = ["a"]

1. Push "a": in_stack={"a"}, stack_order=["a"], stack=[["a",None,0]]
2. "a" dep 0: "b". Push "b": in_stack={"a","b"}, stack_order=["a","b"], stack=[["a",None,1],["b","a",0]]
3. "b" dep 0: "d". Push "d": in_stack={"a","b","d"}, stack_order=["a","b","d"], stack=[["a",None,1],["b","a",1],["d","b",0]]
4. "d" no deps. Pop. in_stack={"a","b"}, stack_order=["a","b"], emitted={"d"}, result=["d"]
5. "b" no more deps. Pop. in_stack={"a"}, stack_order=["a"], emitted={"d","b"}, result=["d","b"]
6. "a" dep 1: "c". Push "c": in_stack={"a","c"}, stack_order=["a","c"], stack=[["a",None,2],["c","a",0]]
7. "c" dep 0: "d". "d" is in emitted. Skip (don't push).
8. "c" no more deps. Pop. in_stack={"a"}, stack_order=["a"], emitted={"d","b","c"}, result=["d","b","c"]
9. "a" no more deps. Pop. in_stack={}, stack_order=[], emitted={"d","b","c","a"}, result=["d","b","c","a"]

Result: ["d", "b", "c", "a"]. Correct!

Now let me think about the `str | None` type hint. This requires Python 3.10+. I'll use it as specified.

Let me also make sure the exception classes are properly defined. The spec says:
- MissingDependency: store both as attributes (package and required_by)
- CycleError: store as attribute `cycle`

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
    result: list[str] = []
    emitted: set[str] = set()
    in_stack: set[str] = set()
    stack_order: list[str] = []
    stack: list[list] = []  # [pkg, required_by, dep_index]

    for target in targets:
        # Attempt to push the target
        if target not in packages:
            raise MissingDependency(target, None)
        if target not in emitted:
            if target in in_stack:
                idx = stack_order.index(target)
                raise CycleError(stack_order[idx:] + [target])
            in_stack.add(target)
            stack_order.append(target)
            stack.append([target, None, 0])

        # Process the stack until empty
        while stack:
            frame = stack[-1]
            pkg = frame[0]
            deps = packages[pkg]

            if frame[2] < len(deps):
                next_dep = deps[frame[2]]
                frame[2] += 1
                # Attempt to push next_dep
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
                # All dependencies processed; emit this package
                stack.pop()
                in_stack.discard(pkg)
                stack_order.pop()
                emitted.add(pkg)
                result.append(pkg)

    return result
```

This looks complete and correct. Let me double-check the requirements:
1. ✅ MissingDependency with package and required_by attributes
2. ✅ CycleError with cycle attribute
3. ✅ resolve returns install order
4. ✅ Only includes packages needed by targets
5. ✅ Each package exactly once
6. ✅ Every package after its dependencies
7. ✅ Depth-first post-order with targets in given order
8. ✅ Dependencies in listed order
9. ✅ Already-emitted packages skipped
10. ✅ MissingDependency raised at the moment DFS reaches that name
11. ✅ CycleError with correct cycle format
12. ✅ No recursion (iterative)
13. ✅ Handles 100,000 deep chains

I think this is good. Let me write the final version.