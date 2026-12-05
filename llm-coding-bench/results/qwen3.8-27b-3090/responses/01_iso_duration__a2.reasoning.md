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

Let me think about the parsing approach:

1. Strip optional leading `-`
2. Must start with `P`
3. Parse date components (Y, M, W, D) in order
4. Optionally parse `T` followed by time components (H, M, S) in order
5. The last component (whether date or time) may have a decimal

Let me think about the regex approach:

The structure is:
- Optional `-`
- `P`
- Date part: optional sequence of Y, M, W, D (each at most once, in order)
- Optional `T` followed by time part: optional sequence of H, M, S (each at most once, in order)
- At least one component total
- If T present, at least one time component

For the number format:
- Integer: `\d+`
- Decimal (only for last component): `\d+[.,]\d+`

Let me think about this more carefully. The "last component present" can have a decimal. So if I have `PT1H30M`, the `30M` is the last and could be `30.5M`. But `1H` cannot be `1.5H` because it's not the last.

Wait, let me re-read: "Each number is a non-negative integer, except that the last component present may have a decimal fraction"

So only the very last component in the entire duration can have a decimal. All others must be integers.

Let me design the parser:

1. Check for leading `-`, remember sign
2. Must start with `P`
3. Parse date components in order: Y, M, W, D
4. If `T` is next, parse time components: H, M, S
5. Validate that at least one component exists
6. Validate that if T is present, at least one time component follows

For parsing, I'll go character by character or use a structured approach:

Let me think of a step-by-step parser:

```python
def parse_duration(s: str) -> float:
    if not s or any(c.isspace() for c in s):
        raise ValueError("Invalid duration")
    
    sign = 1
    i = 0
    if s[0] == '-':
        sign = -1
        i = 1
    
    if i >= len(s) or s[i] != 'P':
        raise ValueError("Must start with P")
    i += 1
    
    # Now parse components
    # Date components: Y, M, W, D
    # Time components (after T): H, M, S
    
    total_seconds = 0.0
    components = []  # list of (value, unit)
    
    # Parse date part
    date_units = [('Y', 365*86400), ('M', 30*86400), ('W', 7*86400), ('D', 86400)]
    time_units = [('H', 3600), ('M', 60), ('S', 1)]
    
    # I need to parse in order, each at most once
    # The last component overall can have a decimal
    
    # Let me collect all components first, then validate
    
    # Actually, let me parse sequentially and track which is last
    
    # Parse date components
    for unit, _ in date_units:
        if i < len(s) and s[i] == unit:
            # Parse number before this unit
            # Wait, the number comes BEFORE the unit letter
            pass
```

Wait, I need to re-read the format. It's `P[nY][nM][nW][nD][T[nH][nM][nS]]` - the number comes before the letter. So it's like `P1Y2M3W4DT5H6M7S`.

Let me restructure:

```
P [number][Y] [number][M] [number][W] [number][D] [T [number][H] [number][M] [number][S]]
```

So the pattern is: number followed by unit letter.

Let me write a proper parser:

```python
def parse_duration(s: str) -> float:
    if not s or any(c.isspace() for c in s):
        raise ValueError("Invalid duration")
    
    sign = 1
    i = 0
    if s[0] == '-':
        sign = -1
        i = 1
    
    if i >= len(s) or s[i] != 'P':
        raise ValueError("Must start with P")
    i += 1
    
    if i >= len(s):
        raise ValueError("At least one component required")
    
    total_seconds = 0.0
    has_component = False
    last_was_decimal = False  # track if we've used decimal (only last can)
    
    # Parse date components in order: Y, M, W, D
    date_units = [('Y', 365*86400), ('M', 30*86400), ('W', 7*86400), ('D', 86400)]
    
    for unit, mult in date_units:
        if i < len(s) and s[i] == unit:
            # Parse the number
            num, i = parse_number(s, i)
            total_seconds += num * mult
            has_component = True
            # Mark that this might be the last (we'll handle decimal later)
    
    # Check for T
    has_time = False
    if i < len(s) and s[i] == 'T':
        i += 1
        if i >= len(s):
            raise ValueError("T must be followed by time components")
        
        time_units = [('H', 3600), ('M', 60), ('S', 1)]
        for unit, mult in time_units:
            if i < len(s) and s[i] == unit:
                num, i = parse_number(s, i)
                total_seconds += num * mult
                has_component = True
                has_time = True
    
    if not has_component:
        raise ValueError("At least one component required")
    
    if i != len(s):
        raise ValueError("Unexpected characters")
    
    return sign * total_seconds
```

Wait, but the issue is that the number comes BEFORE the unit letter. So when I see `s[i] == unit`, the number is already before it. Let me re-think.

Actually no - the format is `P1Y2M` - the number is before the letter. So I need to parse: number, then letter. Let me restructure:

```
P [num Y] [num M] [num W] [num D] [T [num H] [num M] [num S]]
```

So at each step, I check if the next character is a digit (start of a number) or a letter (unit). If it's a digit, I parse the number, then expect the corresponding unit letter.

Let me redo:

```python
def parse_duration(s: str) -> float:
    if not s or any(c.isspace() for c in s):
        raise ValueError("Invalid duration")
    
    sign = 1
    i = 0
    if s[0] == '-':
        sign = -1
        i = 1
    
    if i >= len(s) or s[i] != 'P':
        raise ValueError("Must start with P")
    i += 1
    
    if i >= len(s):
        raise ValueError("At least one component required")
    
    total_seconds = 0.0
    has_component = False
    
    # Date components in order
    date_units = [('Y', 365*86400), ('M', 30*86400), ('W', 7*86400), ('D', 86400)]
    
    for unit, mult in date_units:
        if i < len(s) and s[i].isdigit():
            num, i = parse_number(s, i)
            if i >= len(s) or s[i] != unit:
                raise ValueError(f"Expected {unit}")
            i += 1
            total_seconds += num * mult
            has_component = True
        elif i < len(s) and s[i] == unit:
            # This would be a problem - number must come before unit
            raise ValueError(f"Expected number before {unit}")
    
    # Check for T
    if i < len(s) and s[i] == 'T':
        i += 1
        if i >= len(s):
            raise ValueError("T must be followed by time components")
        
        time_units = [('H', 3600), ('M', 60), ('S', 1)]
        has_time = False
        for unit, mult in time_units:
            if i < len(s) and s[i].isdigit():
                num, i = parse_number(s, i)
                if i >= len(s) or s[i] != unit:
                    raise ValueError(f"Expected {unit}")
                i += 1
                total_seconds += num * mult
                has_component = True
                has_time = True
            elif i < len(s) and s[i] == unit:
                raise ValueError(f"Expected number before {unit}")
        
        if not has_time:
            raise ValueError("T must be followed by at least one time component")
    
    if not has_component:
        raise ValueError("At least one component required")
    
    if i != len(s):
        raise ValueError("Unexpected characters")
    
    return sign * total_seconds
```

Now for `parse_number`, I need to handle:
- Integer: `\d+`
- Decimal (only for last component): `\d+[.,]\d+`

But the constraint is that only the LAST component can have a decimal. So I need to know whether the current component is the last one.

Hmm, this is tricky. I don't know if the current component is the last until I've parsed everything. Let me think of another approach.

Option 1: Parse all numbers as potentially decimal, then validate that only the last one actually has a decimal.

Option 2: Parse all numbers as integers first, then go back and allow the last one to be decimal.

Option 3: Parse everything, collect the components, then validate.

I think the cleanest approach is:
1. Parse all components, allowing decimals in any of them
2. Track which components had decimals
3. Validate that only the last component (if any) had a decimal

Let me restructure:

```python
def parse_duration(s: str) -> float:
    if not s or any(c.isspace() for c in s):
        raise ValueError("Invalid duration")
    
    sign = 1
    i = 0
    if s[0] == '-':
        sign = -1
        i = 1
    
    if i >= len(s) or s[i] != 'P':
        raise ValueError("Must start with P")
    i += 1
    
    if i >= len(s):
        raise ValueError("At least one component required")
    
    total_seconds = 0.0
    has_component = False
    decimal_positions = []  # track which component indices had decimals
    component_count = 0
    
    # Date components in order
    date_units = [('Y', 365*86400), ('M', 30*86400), ('W', 7*86400), ('D', 86400)]
    
    for unit, mult in date_units:
        if i < len(s) and s[i].isdigit():
            num, i, is_decimal = parse_number(s, i)
            if i >= len(s) or s[i] != unit:
                raise ValueError(f"Expected {unit}")
            i += 1
            total_seconds += num * mult
            has_component = True
            component_count += 1
            if is_decimal:
                decimal_positions.append(component_count)
    
    # Check for T
    if i < len(s) and s[i] == 'T':
        i += 1
        if i >= len(s):
            raise ValueError("T must be followed by time components")
        
        time_units = [('H', 3600), ('M', 60), ('S', 1)]
        has_time = False
        for unit, mult in time_units:
            if i < len(s) and s[i].isdigit():
                num, i, is_decimal = parse_number(s, i)
                if i >= len(s) or s[i] != unit:
                    raise ValueError(f"Expected {unit}")
                i += 1
                total_seconds += num * mult
                has_component = True
                component_count += 1
                if is_decimal:
                    decimal_positions.append(component_count)
                has_time = True
            elif i < len(s) and s[i] == unit:
                raise ValueError(f"Expected number before {unit}")
        
        if not has_time:
            raise ValueError("T must be followed by at least one time component")
    
    if not has_component:
        raise ValueError("At least one component required")
    
    if i != len(s):
        raise ValueError("Unexpected characters")
    
    # Validate decimal: only the last component can have a decimal
    if decimal_positions:
        if decimal_positions[-1] != component_count or len(decimal_positions) > 1:
            raise ValueError("Only the last component may have a decimal")
    
    return sign * total_seconds
```

Wait, I also need to handle the case where a non-last component has a decimal. Let me simplify: if any decimal position is not the last component, it's invalid.

Actually, let me simplify further: if there's any decimal, it must be on the last component. So:
- If `decimal_positions` is non-empty, it must be exactly `[component_count]`

Let me also think about edge cases:
- `P` alone → invalid (no components)
- `PT` → invalid (no time components)
- `P1Y` → valid, 365*86400
- `PT1H` → valid, 3600
- `PT0,5H` → valid, 0.5*3600 = 1800
- `-PT5M` → valid, -5*60 = -300
- `P1Y2M` → valid
- `P2M1Y` → invalid (wrong order)
- `P1Y1Y` → invalid (duplicate)
- `PT1H1H` → invalid (duplicate)
- `P1.5Y` → invalid (decimal not on last... wait, it IS the last)
- `P1.5Y2M` → invalid (decimal not on last)
- `P1Y2.5M` → valid (decimal on last)
- `P1Y2M3.5W` → invalid (W after M is wrong order... wait, W comes before D but after M? Let me re-check)

Wait, the order is: Y, M, W, D. So `P1Y2M3W4D` is valid. But `P1Y3W2M` is not (W before M is wrong).

Actually wait, re-reading: "Components must appear in exactly this order" - Y, M, W, D, T, H, M, S.

So the order is fixed: Y first, then M, then W, then D, then T, then H, then M, then S.

My parser already handles this by iterating in order.

Now let me think about the `parse_number` function:

```python
def parse_number(s, i):
    start = i
    is_decimal = False
    # Parse digits
    while i < len(s) and s[i].isdigit():
        i += 1
    # Check for decimal
    if i < len(s) and s[i] in ('.', ','):
        is_decimal = True
        i += 1
        # Must have at least one digit after
        if i >= len(s) or not s[i].isdigit():
            raise ValueError("Invalid decimal")
        while i < len(s) and s[i].isdigit():
            i += 1
    # Parse the number
    num_str = s[start:i]
    # Replace comma with dot for float parsing
    num_str = num_str.replace(',', '.')
    return float(num_str), i, is_decimal
```

Wait, but I need to be careful. The number must be a non-negative integer (or decimal for last). So no leading `+` or `-` in the number itself. The only `-` is the optional leading one for the whole duration.

Also, I should make sure the number has at least one digit before the decimal point. Let me check: "digits, then `.` or `,`, then digits" - so yes, at least one digit on each side.

Let me also handle the case where the number is just `0` or `00` - those should be fine as they're non-negative integers.

What about `00.5`? The spec says "digits, then . or , then digits" - I think leading zeros are fine since it says "digits" (plural or singular).

Actually wait, let me re-read: "Each number is a non-negative integer, except that the last component present may have a decimal fraction: digits, then . or , then digits (e.g. 1.5, 0,25)."

So the format for the decimal is: one or more digits, then `.` or `,`, then one or more digits. That's clear.

Let me also think about what happens with `P0S` - that should be valid, 0 seconds.

What about `P0.0S`? That should be valid too (decimal on last component).

Now let me also consider: what if the input is just `P`? That should be invalid (no components).

What about `PT`? Invalid (no time components after T).

What about `P1Y T`? No whitespace allowed, so this would be caught by the whitespace check.

Let me also think about: what if there's a character that's not a digit, not a valid unit letter, not T, not P, not -, not ., not ,? That should be caught by the parsing logic.

Let me trace through `PT1H30M`:
- i=0: 'P', i becomes 1
- Date units: s[1]='T', not a digit, not Y/M/W/D → skip all date units
- s[1]='T', i becomes 2
- Time units: s[2]='1', isdigit → parse number: "1", i=3, s[3]='H' → match! total=3600, component_count=1
- s[4]='3', isdigit → parse number: "30", i=6, s[6]='M' → match! total=3600+1800=5400, component_count=2
- s[7]='S'? No, s[7] doesn't exist (len=7). Wait, "PT1H30M" has length 7.
  - P(0) T(1) 1(2) H(3) 3(4) 0(5) M(6)
  - After parsing "30" starting at i=4: i goes to 6, s[6]='M' → match, i=7
  - Next time unit is S: i=7, len=7, so i < len(s) is False → skip
- has_time = True
- i=7, len=7 → OK
- Return 5400 ✓

Let me trace `P1W`:
- i=0: 'P', i=1
- Date units: s[1]='1', isdigit → parse "1", i=2, s[2]='W' → match! total=604800, component_count=1
- s[3]='D'? No, len=3. i=3, len=3 → skip D
- s[3] doesn't exist, so no T
- Return 604800 ✓

Let me trace `PT0,5H`:
- i=0: 'P', i=1
- Date units: s[1]='T', not digit → skip all
- s[1]='T', i=2
- Time units: s[2]='0', isdigit → parse: "0", then s[3]=',' → decimal! i=4, s[4]='5' → digit, i=5. num_str="0,5" → 0.5. i=5, s[5]='H' → match! total=0.5*3600=1800, component_count=1, is_decimal=True
- s[6] doesn't exist → skip M, S
- has_time=True
- decimal_positions=[1], component_count=1 → OK
- Return 1800 ✓

Let me trace `-PT5M`:
- s[0]='-', sign=-1, i=1
- s[1]='P', i=2
- Date units: s[2]='T' → skip
- s[2]='T', i=3
- Time units: s[3]='5', parse "5", i=4, s[4]='M' → match! total=300, component_count=1
- s[5] doesn't exist → skip S
- Return -300 ✓

Now let me think about error cases:
- `P1Y2M3W` → valid (Y, M, W in order)
- `P3W2M1Y` → Let's trace: s[1]='3', parse "3", i=2, s[2]='W' → but we're checking Y first! s[2] != 'Y' → ValueError ✓
- `P1Y1Y` → s[1]='1', parse "1", i=2, s[2]='Y' → match. Then s[3]='1', parse "1", i=4, s[4]='Y' → but we're checking M now! s[4] != 'M' → ValueError ✓

Wait, that's not quite right. Let me re-trace `P1Y1Y`:
- i=0: 'P', i=1
- Date units loop:
  - Y: s[1]='1', isdigit → parse "1", i=2, s[2]='Y' → match! i=3, total=365*86400
  - M: s[3]='1', isdigit → parse "1", i=4, s[4]='Y' → s[4] != 'M' → ValueError ✓

Good.

What about `P1Y2M3W4D5H`? 
- After D: i points to '5'
- s[i] != 'T' → no time part
- But '5H' is left unparsed → i != len(s) → ValueError ✓

What about `P1YT5H`?
- After D: i points to 'T'
- s[i] == 'T' → i++
- Time: s[i]='5', parse "5", i points to 'H' → match!
- Valid! ✓

What about `P1Y2M3W4DT`?
- After D: i points to 'T'
- s[i] == 'T' → i++
- i == len(s) → ValueError "T must be followed by time components" ✓

What about `P`?
- i=0: 'P', i=1
- i == len(s) → ValueError "At least one component required" ✓

What about `PT`?
- i=0: 'P', i=1
- Date units: s[1]='T', not digit → skip all
- s[1]='T', i=2
- i == len(s) → ValueError ✓

What about `P1.5Y2M`?
- Y: parse "1.5" (decimal), i points to 'Y' → match. decimal_positions=[1]
- M: parse "2", i points to 'M' → match. component_count=2
- decimal_positions=[1], component_count=2 → 1 != 2 → ValueError ✓

What about `P1Y2.5M`?
- Y: parse "1", match. component_count=1
- M: parse "2.5" (decimal), match. component_count=2, decimal_positions=[2]
- decimal_positions=[2], component_count=2 → OK ✓

What about `P1.5Y2.5M`?
- Y: parse "1.5" (decimal), match. component_count=1, decimal_positions=[1]
- M: parse "2.5" (decimal), match. component_count=2, decimal_positions=[1,2]
- len(decimal_positions) > 1 → ValueError ✓

What about `P1Y2M3W4DT5H6M7.5S`?
- All valid, decimal only on last (S) ✓

What about `P1Y2M3W4DT5H6M7S8`?
- After S: i points to '8'
- i != len(s) → ValueError ✓

What about `P1Y2M3W4DT5H6M7S8S`?
- After S: i points to '8'
- i != len(s) → ValueError ✓

What about `P1Y2M3W4DT5H6M7S`?
- All good, no decimal ✓

What about `P1Y2M3W4DT5H6M7S` with a lowercase letter?
- The unit check `s[i] != unit` would fail since unit is uppercase → ValueError ✓

What about `p1Y`?
- s[0] != 'P' (it's 'p') → ValueError ✓

What about `P1y`?
- Parse "1", i points to 'y', 'y' != 'Y' → ValueError ✓

What about `P 1Y`?
- Whitespace check catches it → ValueError ✓

What about `P1.Y`?
- Parse: "1", then s[i]='.', is_decimal=True, i++, s[i]='Y' → not a digit → ValueError ✓

What about `P1.5`?
- Parse "1.5", i points to end. But we need a unit letter! i >= len(s) → ValueError ✓

What about `P.5Y`?
- s[1]='.', not a digit → skip Y in date loop
- s[1] != 'T' → no time
- has_component = False → ValueError ✓

Hmm wait, what about `P0Y`? That should be valid, 0 seconds.
- Parse "0", match Y. total=0. has_component=True. Return 0. ✓

What about `P0.0S`?
- Parse "0.0" (decimal), match S. total=0. decimal_positions=[1], component_count=1. Return 0. ✓

I think the logic is solid. Let me also handle the edge case where the number is empty (no digits before the unit). But since I check `s[i].isdigit()` before parsing, this shouldn't happen.

Wait, what about `P00Y`? That's "00" which is a valid non-negative integer. Should be fine.

What about `P00.5Y`? "00.5" → 0.5. Valid if it's the last component.

Let me also think about very large numbers. Python handles big integers natively, and float can handle large values. Should be fine.

One more thing: the spec says "No whitespace is allowed anywhere." I check for this at the start.

Also: "Letters are uppercase only." This is enforced by the unit matching (we only match uppercase letters).

Let me also consider: what if there's a `+` sign? Like `+P1Y`? The spec only mentions optional leading `-`. So `+` would not be recognized and would cause an error. Let me make sure:
- s[0]='+', not '-', so sign=1, i=0
- s[0]='+', not 'P' → ValueError ✓

What about `--P1Y`?
- s[0]='-', sign=-1, i=1
- s[1]='-', not 'P' → ValueError ✓

I think the implementation is solid. Let me write the final version.

Actually, wait. Let me reconsider the `parse_number` function. I need to make sure that:
1. At least one digit before the decimal (or just digits for integer)
2. If decimal, at least one digit after
3. No other characters

```python
def _parse_number(s, i):
    start = i
    is_decimal = False
    # Must start with a digit (already checked by caller)
    while i < len(s) and s[i].isdigit():
        i += 1
    # Check for decimal separator
    if i < len(s) and s[i] in ('.', ','):
        is_decimal = True
        i += 1
        if i >= len(s) or not s[i].isdigit():
            raise ValueError("Invalid number: expected digit after decimal separator")
        while i < len(s) and s[i].isdigit():
            i += 1
    num_str = s[start:i].replace(',', '.')
    return float(num_str), i, is_decimal
```

This looks good. The caller ensures s[i] is a digit before calling.

Let me finalize the code now.

Actually, one more thought: what about `P1Y2M3W4DT5H6M7S` where after S there's nothing? That's fine, i == len(s).

What about `P1Y2M3W4DT5H6M7S8S`? After parsing 7S, i points to '8'. Then we check for more time units (none left in the loop). Then i != len(s) → error. ✓

What about `P1Y2M3W4DT5H6M7S8H`? Same thing, i != len(s) → error. ✓

I'm satisfied with the logic. Let me write the final clean version.

One more edge case: what if the string is just `-`? 
- s[0]='-', sign=-1, i=1
- i >= len(s) → s[1] doesn't exist, so `i >= len(s)` is True → ValueError ✓

What about `-P`?
- sign=-1, i=1
- s[1]='P', i=2
- i >= len(s) → ValueError ✓

What about an empty string?
- `not s` → ValueError ✓

I think I've covered all cases. Let me write the final solution.