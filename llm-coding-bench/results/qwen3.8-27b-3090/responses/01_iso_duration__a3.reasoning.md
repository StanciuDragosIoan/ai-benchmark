Let me carefully analyze the requirements for parsing ISO 8601 durations:

Format: `P[nY][nM][nW][nD][T[nH][nM][nS]]`

Rules:
1. Must start with `P`
2. Optional leading `-` negates the whole duration
3. Units in order: Y, M (before T), W, D, then T, then H, M (after T), S
4. Each component at most once
5. Numbers are non-negative integers, except the LAST component present may have a decimal fraction
6. Decimal fraction: digits, then `.` or `,`, then digits
7. At least one component required
8. If T is present, at least one time component (H, M, S) must follow
9. Letters uppercase only
10. No whitespace
11. Raise ValueError for invalid input

Let me think about the parsing:

- Optional `-` at the start
- Must start with `P`
- Then date components: Y, M, W, D (in that order, each optional)
- Optional `T`
- If T present, time components: H, M, S (in that order, each optional, but at least one required)
- At least one component total

The "last component present may have a decimal fraction" rule means:
- If the last component is, say, S, then S can be `1.5` or `0,25`
- But if there are components after it, those must be integers
- Actually, re-reading: "Each number is a non-negative integer, except that the last component present may have a decimal fraction"

So only the very last component in the string can have a decimal. All others must be plain integers.

Let me think about the regex approach:

The structure is:
- Optional `-`
- `P`
- Date part: optional sequence of Y, M, W, D (in order)
- Optional `T`
- Time part: optional sequence of H, M, S (in order)

But at least one component must be present.

Let me think about this more carefully with a regex or manual parsing.

Actually, let me use a manual parsing approach with a regex for the number part.

A number is either:
- Integer: `\d+`
- Decimal (only for last component): `\d+[.,]\d+`

Let me think about the structure:

```
^(-)?P((\d+Y)?(\d+M)?(\d+W)?(\d+D)?)(T(\d+H)?(\d+M)?(\d+S)?)?$
```

But with the constraint that:
- At least one component must be present
- If T is present, at least one of H, M, S must be present
- Only the last component can have a decimal

The decimal constraint makes a pure regex tricky. Let me think...

Actually, I can use a regex to capture the structure, then validate the decimal constraint separately.

Let me define a number pattern that allows optional decimal:
- `\d+(?:[.,]\d+)?`

But I need to enforce that only the LAST component has a decimal. So I'll parse with a more permissive regex, then check.

Let me think of a different approach:

1. Strip optional leading `-`
2. Must start with `P`
3. Parse the rest component by component

Let me use a regex approach:

```python
import re

def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise ValueError("Input must be a string")
    
    # No whitespace
    if any(c.isspace() for c in s):
        raise ValueError("No whitespace allowed")
    
    # Optional leading minus
    negative = False
    if s.startswith('-'):
        negative = True
        s = s[1:]
    
    if not s.startswith('P'):
        raise ValueError("Must start with P")
    
    s = s[1:]
    
    # Now parse components
    # The structure is: [nY][nM][nW][nD][T[nH][nM][nS]]
    # At least one component required
    
    # Let me use a regex to match the overall structure
    # Number pattern (allowing decimal for flexibility, will validate later)
    num = r'\d+(?:[.,]\d+)?'
    
    pattern = rf'^({num}Y)?({num}M)?({num}W)?({num}D)?(T({num}H)?({num}M)?({num}S)?)?$'
    
    m = re.match(pattern, s)
    if not m:
        raise ValueError(f"Invalid duration: {s}")
    
    # Check at least one component
    groups = m.groups()
    # groups: (Y, M, W, D, T-part, H, M-time, S)
    if not any(groups):
        raise ValueError("At least one component required")
    
    # Check if T is present, at least one time component
    if groups[4] is not None:  # T part is present
        if groups[5] is None and groups[6] is None and groups[7] is None:
            raise ValueError("T must be followed by at least one time component")
    
    # Now validate that only the last component has a decimal
    # Find the last non-None group
    # The components in order are: Y(0), M(1), W(2), D(3), H(5), M-time(6), S(7)
    component_indices = [0, 1, 2, 3, 5, 6, 7]
    present_components = [(i, groups[i]) for i in component_indices if groups[i] is not None]
    
    if not present_components:
        raise ValueError("At least one component required")
    
    last_idx = len(present_components) - 1
    for i, (idx, val) in enumerate(present_components):
        if i != last_idx and ('.' in val or ',' in val):
            raise ValueError("Only the last component may have a decimal")
    
    # Calculate total seconds
    total = 0.0
    if groups[0] is not None:
        total += float(groups[0].replace(',', '.')) * 365 * 86400
    if groups[1] is not None:
        total += float(groups[1].replace(',', '.')) * 30 * 86400
    if groups[2] is not None:
        total += float(groups[2].replace(',', '.')) * 7 * 86400
    if groups[3] is not None:
        total += float(groups[3].replace(',', '.')) * 86400
    if groups[5] is not None:
        total += float(groups[5].replace(',', '.')) * 3600
    if groups[6] is not None:
        total += float(groups[6].replace(',', '.')) * 60
    if groups[7] is not None:
        total += float(groups[7].replace(',', '.'))
    
    if negative:
        total = -total
    
    return total
```

Wait, let me check the examples:
- `parse_duration("PT1H30M") == 5400` → 1*3600 + 30*60 = 3600 + 1800 = 5400 ✓
- `parse_duration("P1W") == 604800` → 1*7*86400 = 604800 ✓
- `parse_duration("PT0,5H") == 1800` → 0.5*3600 = 1800 ✓

Let me also think about edge cases:
- `P` alone → should raise ValueError (no components)
- `PT` → should raise ValueError (T with no time components)
- `P0Y` → valid, returns 0.0
- `-PT5M` → -300
- `P1Y2M3W4D5H6M7S` → all components
- `P1.5Y` → valid (last component has decimal)
- `P1.5Y2M` → invalid (non-last component has decimal)

Wait, what about `P0Y`? The number is `0`, which is a non-negative integer. That should be valid.

What about empty numbers? The regex `\d+` requires at least one digit, so that's fine.

What about `P00Y`? That's `00` which is a valid non-negative integer (just with leading zeros). I think that's fine.

Let me also consider: what if the input is just `P`? The regex would match with all groups None, and we'd raise ValueError. Good.

What about `PT`? The regex would match with groups[4] = 'T' (wait, no). Let me re-examine the regex.

Actually wait, my regex has `(T({num}H)?({num}M)?({num}S)?)?` - the T is inside the group. So if T is present but no H, M, S follow, the group would match `T` with the inner groups being None. Let me check:

`T` alone: `(T({num}H)?({num}M)?({num}S)?)` would match `T` with groups 5, 6, 7 all None. Then my check `if groups[4] is not None` would be True (it's 'T'), and then all of 5, 6, 7 are None, so we raise ValueError. Good.

Wait, actually I need to double-check the group numbering. Let me recount:

```
^({num}Y)?({num}M)?({num}W)?({num}D)?(T({num}H)?({num}M)?({num}S)?)?$
```

Group 1: `({num}Y)?`
Group 2: `({num}M)?`
Group 3: `({num}W)?`
Group 4: `({num}D)?`
Group 5: `(T({num}H)?({num}M)?({num}S)?)?`
Group 6: `({num}H)?`
Group 7: `({num}M)?`
Group 8: `({num}S)?`

So groups[0] through groups[7] in Python (0-indexed):
- groups[0] = Y value
- groups[1] = M (month) value
- groups[2] = W value
- groups[3] = D value
- groups[4] = T part (the whole `TH...M...S...` string or None)
- groups[5] = H value
- groups[6] = M (minute) value
- groups[7] = S value

That looks correct.

Now, one issue: the `num` pattern is `\d+(?:[.,]\d+)?`. This allows decimals in any position. I then validate that only the last component has a decimal. That should work.

But wait, there's a subtlety. What about a number like `1.2.3`? The regex `\d+(?:[.,]\d+)?` would match `1.2` and then `.3` would be left over, causing the overall match to fail. Good.

What about `1,2,3`? Same thing, would fail. Good.

What about just `.` or `,`? The regex requires `\d+` before and after, so that's fine.

Let me also think about whether the regex could match something unexpected. For example, `P1Y2M3W4D` - all date components, no T. That should be valid.

`P1Y2M3W4DT5H` - date components + T + H. Valid.

What about `P1Y2M3W4DT`? T with no time components. My check would catch this.

I think the solution is solid. Let me also make sure I handle the case where `s` is empty or just `-` or just `P`.

- `""` → doesn't start with P (or -), ValueError
- `"-"` → after stripping -, s is "", doesn't start with P, ValueError
- `"P"` → after stripping P, s is "", regex won't match (all optional groups are None, but the regex `^...?$` would actually match empty string!). 

Wait, let me check: `^({num}Y)?({num}M)?({num}W)?({num}D)?(T({num}H)?({num}M)?({num}S)?)?$`

If s is empty, all groups are optional, so the regex would match with all groups None. Then my check `if not any(groups)` would catch it. Good.

Actually wait, `re.match` with `^...$` on an empty string - would it match? Let me think... Yes, all groups are optional (have `?`), so the empty string would match. Then `groups` would be all None, and `any(groups)` would be False, so we'd raise ValueError. 

Let me also consider: what if someone passes a non-string? The type hint says `str`, but I should probably handle it. Actually, the problem says "Raise ValueError for any input that does not follow these rules." I'll add a type check.

Actually, let me reconsider. The problem says the function signature is `parse_duration(s: str) -> float`. I'll assume it always gets a string, but I'll add a basic check just in case.

Let me also think about whether `float()` conversion could fail. If the number is valid (digits, optional decimal), `float()` should handle it fine. The only issue is the comma, which I replace with dot.

One more thing: the problem says "No whitespace is allowed anywhere." I should check for this. Actually, the regex won't match whitespace anyway since it's anchored with `^...$` and only allows specific characters. But let me add an explicit check for clarity.

Actually, the regex approach already handles this - if there's whitespace, the regex won't match. So I don't strictly need the explicit check, but it doesn't hurt.

Let me finalize my solution. I think it's correct. Let me write it out cleanly.

Wait, one more edge case: what about `P-1Y`? The `-` is only allowed at the very beginning. My parsing strips the leading `-` first, then expects `P`. So `P-1Y` would fail because after stripping `P`, we'd have `-1Y` which doesn't match the regex. Good.

What about `--PT5M`? After stripping first `-`, we have `-PT5M`. Then we check if it starts with `P` - it doesn't (it starts with `-`). So ValueError. Good.

Actually wait, I only strip ONE leading `-`. Let me re-read my code... Yes, I only strip one. So `--PT5M` → strip one `-` → `-PT5M` → doesn't start with `P` → ValueError. Good.

I'm satisfied the solution is correct. Let me write the final version.