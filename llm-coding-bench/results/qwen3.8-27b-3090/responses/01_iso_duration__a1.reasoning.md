Let me carefully analyze the requirements for parsing ISO 8601 durations:

Format: `P[nY][nM][nW][nD][T[nH][nM][nS]]`

Rules:
1. Must start with `P`
2. Optional leading `-` negates the whole duration
3. Units in order: Y, M (before T), W, D, then T, then H, M (after T), S
4. Each component appears at most once
5. Numbers are non-negative integers, except the LAST component present may have a decimal fraction
6. Decimal fraction: digits, then `.` or `,`, then digits
7. At least one component required
8. If T is present, at least one time component must follow
9. Letters uppercase only
10. No whitespace

Let me think about the parsing:

- Optional `-` at the start
- Must start with `P`
- Then date components: Y, M, W, D (in that order, each optional)
- Optional `T`
- If T present, time components: H, M, S (in that order, each optional, but at least one required)
- At least one component total

The "last component" rule: the last component present (whether date or time) may have a decimal. All others must be integers.

Let me think about this more carefully. "Each number is a non-negative integer, except that the last component present may have a decimal fraction"

So if I have `PT1H30M`, the last component is `30M`, so `30` must be integer (it is), and `1` must be integer (it is). If I have `PT1.5H30M`, that would be invalid because `1.5` is not the last component.

Wait, let me re-read: "the last component present may have a decimal fraction". So only the last one CAN have a decimal, but it doesn't HAVE to. All others MUST be integers.

Let me design the parser:

1. Check for leading `-`
2. Must start with `P`
3. Parse date components in order: Y, M, W, D
4. Optionally parse `T`
5. If T, parse time components in order: H, M, S
6. Validate that at least one component exists
7. If T present, at least one time component must follow
8. The last component (by position in the string) may have a decimal

Let me think about how to track "last component". I'll parse all components and track which one is last.

Actually, let me think about this differently. I'll parse the string character by character or use a regex approach.

Let me use a structured approach:

1. Strip optional leading `-`
2. Must start with `P`
3. After `P`, parse date components in order
4. After date components, optionally `T`
5. After `T`, parse time components in order
6. End of string

For each component, the number is either:
- Integer: one or more digits
- Decimal: one or more digits, then `.` or `,`, then one or more digits

But only the LAST component can be decimal.

Let me think about the order of components:
- Date: Y, M, W, D
- Time: H, M, S

The "last component present" means the last one in the sequence that actually appears.

Let me code this step by step:

```python
def parse_duration(s: str) -> float:
    if not isinstance(s, str):
        raise ValueError("Input must be a string")
    
    # No whitespace allowed
    if any(c.isspace() for c in s):
        raise ValueError("No whitespace allowed")
    
    if not s:
        raise ValueError("Empty string")
    
    negative = False
    idx = 0
    
    if s[0] == '-':
        negative = True
        idx = 1
    
    if idx >= len(s) or s[idx] != 'P':
        raise ValueError("Must start with P")
    idx += 1
    
    # Define components in order
    # Date: Y, M, W, D
    # Time: H, M, S
    
    components = []  # list of (value, unit)
    
    # Parse date components
    date_units = ['Y', 'M', 'W', 'D']
    time_units = ['H', 'M', 'S']
    
    # We need to parse in order
    # After P, we can have date components, then optional T, then time components
    
    # Let me parse component by component
    # A component is: number + unit_letter
    
    # First, let's figure out the structure
    # P [date_components] [T [time_components]]
    
    # Parse date components
    for unit in date_units:
        if idx < len(s) and s[idx] == unit:
            # Parse number before this unit
            # Wait, the number comes BEFORE the unit
            # So I need to parse number first, then check unit
            pass
    
    # Actually, let me re-think. The format is P[nY][nM][nW][nD][T[nH][nM][nS]]
    # So it's: number followed by unit letter
    # P1Y2M3W4DT1H2M3S
    
    # Let me parse it differently:
    # After P, I expect either a digit (start of a number) or T (start of time part) or end (invalid)
    
    # Let me use a state machine approach
    
    # State: after P, expecting date component or T
    # After a date component, expecting another date component or T or end
    # After T, expecting time component
    # After a time component, expecting another time component or end
    
    # Let me parse numbers and units in sequence
    
    # I'll collect all (number, unit) pairs in order
    # Then validate the order
    
    # Actually, let me just parse sequentially:
    
    parsed_components = []  # list of (number_string, unit_char)
    
    # Parse date part
    in_time = False
    
    while idx < len(s):
        if s[idx] == 'T' and not in_time:
            in_time = True
            idx += 1
            continue
        
        # Parse a number
        num_start = idx
        while idx < len(s) and (s[idx].isdigit() or s[idx] in '.'):
            idx += 1
        
        # Wait, I need to handle comma too for decimal
        # Let me be more careful
        
        # Actually, let me parse the number more carefully
        # A number is: digits [ ( '.' | ',' ) digits ]
        
        if idx >= len(s) or not s[idx].isdigit():
            raise ValueError(f"Expected digit at position {idx}")
        
        num_str = ''
        while idx < len(s) and s[idx].isdigit():
            num_str += s[idx]
            idx += 1
        
        # Check for decimal
        if idx < len(s) and s[idx] in ('.', ','):
            num_str += s[idx]
            idx += 1
            if idx >= len(s) or not s[idx].isdigit():
                raise ValueError("Expected digit after decimal separator")
            while idx < len(s) and s[idx].isdigit():
                num_str += s[idx]
                idx += 1
        
        # Now expect a unit letter
        if idx >= len(s) or s[idx] not in 'YMW DHS':
            raise ValueError(f"Expected unit letter at position {idx}")
        
        unit = s[idx]
        idx += 1
        
        parsed_components.append((num_str, unit))
    
    # Now validate
    if not parsed_components:
        raise ValueError("At least one component required")
    
    # Check if T was present
    # Hmm, I lost track of whether T was present. Let me redo this.
```

Wait, I'm losing track of whether T was present. Let me restructure.

Actually, let me think about this more carefully. The structure is:
- `P` followed by zero or more date components (Y, M, W, D in order)
- Optionally `T` followed by one or more time components (H, M, S in order)
- OR just date components without T

So the valid structures are:
- `P` + date_components (at least one)
- `P` + date_components + `T` + time_components (at least one time)
- `P` + `T` + time_components (at least one time)

Let me restructure:

```python
def parse_duration(s: str) -> float:
    if not s or any(c.isspace() for c in s):
        raise ValueError("Invalid input")
    
    negative = False
    idx = 0
    
    if s[0] == '-':
        negative = True
        idx = 1
    
    if idx >= len(s) or s[idx] != 'P':
        raise ValueError("Must start with P")
    idx += 1
    
    # Now parse components
    # We'll track: date_components, had_T, time_components
    
    date_components = []  # (num_str, unit)
    time_components = []  # (num_str, unit)
    had_T = False
    
    # Parse date components: Y, M, W, D in order
    date_order = ['Y', 'M', 'W', 'D']
    time_order = ['H', 'M', 'S']
    
    # For date part
    expected_date_idx = 0
    while idx < len(s) and s[idx] != 'T':
        # Parse number
        if not s[idx].isdigit():
            raise ValueError(f"Expected digit at position {idx}")
        
        num_str = ''
        while idx < len(s) and s[idx].isdigit():
            num_str += s[idx]
            idx += 1
        
        if idx < len(s) and s[idx] in ('.', ','):
            num_str += s[idx]
            idx += 1
            if idx >= len(s) or not s[idx].isdigit():
                raise ValueError("Expected digit after decimal")
            while idx < len(s) and s[idx].isdigit():
                num_str += s[idx]
                idx += 1
        
        # Expect unit
        if idx >= len(s):
            raise ValueError("Expected unit letter")
        
        unit = s[idx]
        if unit not in date_order:
            raise ValueError(f"Unexpected unit {unit}")
        
        # Check order
        if date_order.index(unit) != expected_date_idx:
            raise ValueError(f"Units out of order: expected {date_order[expected_date_idx]}, got {unit}")
        
        expected_date_idx += 1
        idx += 1
        date_components.append((num_str, unit))
    
    # Check for T
    if idx < len(s) and s[idx] == 'T':
        had_T = True
        idx += 1
        
        # Parse time components
        expected_time_idx = 0
        while idx < len(s):
            if not s[idx].isdigit():
                raise ValueError(f"Expected digit at position {idx}")
            
            num_str = ''
            while idx < len(s) and s[idx].isdigit():
                num_str += s[idx]
                idx += 1
            
            if idx < len(s) and s[idx] in ('.', ','):
                num_str += s[idx]
                idx += 1
                if idx >= len(s) or not s[idx].isdigit():
                    raise ValueError("Expected digit after decimal")
                while idx < len(s) and s[idx].isdigit():
                    num_str += s[idx]
                    idx += 1
            
            if idx >= len(s):
                raise ValueError("Expected unit letter")
            
            unit = s[idx]
            if unit not in time_order:
                raise ValueError(f"Unexpected unit {unit}")
            
            if time_order.index(unit) != expected_time_idx:
                raise ValueError(f"Units out of order: expected {time_order[expected_time_idx]}, got {unit}")
            
            expected_time_idx += 1
            idx += 1
            time_components.append((num_str, unit))
    
    # Validate
    if not date_components and not time_components:
        raise ValueError("At least one component required")
    
    if had_T and not time_components:
        raise ValueError("T must be followed by at least one time component")
    
    # Check decimal rule: only the last component can have a decimal
    all_components = date_components + time_components
    last_idx = len(all_components) - 1
    for i, (num_str, unit) in enumerate(all_components):
        if i != last_idx and ('.' in num_str or ',' in num_str):
            raise ValueError("Only the last component may have a decimal fraction")
    
    # Calculate total seconds
    unit_seconds = {
        'Y': 365 * 86400,
        'M': 30 * 86400,  # before T
        'W': 7 * 86400,
        'D': 86400,
        'H': 3600,
        'S': 1,
    }
    # M after T is 60
    
    total = 0.0
    for i, (num_str, unit) in enumerate(all_components):
        value = float(num_str.replace(',', '.'))
        if unit == 'M':
            # Need to determine if it's before or after T
            if i < len(date_components):
                total += value * 30 * 86400
            else:
                total += value * 60
        else:
            total += value * unit_seconds[unit]
    
    if negative:
        total = -total
    
    return total
```

Wait, I need to be more careful about the 'M' unit. In date_components, M means month (30 days). In time_components, M means minute (60 seconds).

Let me also double-check: the problem says "M (before T) = 30 days" and "M (after T) = minute". So I need to distinguish based on position.

Let me also reconsider the decimal rule. "the last component present may have a decimal fraction". This means:
- If there are multiple components, only the last one can have a decimal
- The last one CAN have a decimal but doesn't have to
- All others MUST be integers

Let me also think about edge cases:
- `P` alone → invalid (no components)
- `PT` → invalid (T with no time components)
- `P0Y` → valid, 0 seconds
- `PT0S` → valid, 0 seconds
- `P1.5Y` → valid (last component has decimal)
- `P1.5Y2M` → invalid (first component has decimal but isn't last)
- `PT1H2.5M` → valid (last component has decimal)
- `PT1.5H2M` → invalid (first component has decimal but isn't last)

Wait, what about `P1Y2.5M`? The last component is `2.5M`, so that's valid. And `P1.5Y2M` is invalid because `1.5Y` is not the last.

What about a single component with decimal? `P1.5Y` - valid, it's the last (and only) component.

What about `PT0,5H`? The example says this equals 1800. So `0,5` is parsed as `0.5`, and `0.5 * 3600 = 1800`. ✓

Let me also think about: can the number be just `0`? Yes, "non-negative integer". Can it be `00`? The problem says "digits" so I think `00` would be valid as a number. Let me allow it.

What about `.5`? The problem says "digits, then . or ,, then digits". So the number must start with digits. `.5` would be invalid.

What about `5.`? "digits, then . or ,, then digits" - so after the separator, there must be digits. `5.` would be invalid.

Let me also handle the case where the number is just digits (integer) - that's always valid.

One more thing: "No whitespace is allowed anywhere." - I should check for any whitespace character.

Let me also make sure I handle the case where after parsing, there are extra characters. My loop should consume the entire string.

Actually wait, let me re-examine my parsing loop. In the date part, I loop while `s[idx] != 'T'`. But what if there's a character that's neither a digit nor 'T'? Like `PX`? Let me make sure I raise an error.

In my current code, if `s[idx]` is not a digit and not 'T', I'll hit the `if not s[idx].isdigit()` check and raise an error. Good.

But wait, what about lowercase letters? The problem says "Letters are uppercase only." So if I see a lowercase letter, it should be an error. My check `if unit not in date_order` would catch this since date_order only has uppercase.

What about other characters like `+`, `=`, etc.? They'd be caught by the digit check or the unit check.

Let me also think: what if the string is just `P`? Then `date_components` is empty and `time_components` is empty, so we raise "At least one component required". Good.

What about `PT`? `had_T` is True, `time_components` is empty, so we raise "T must be followed by at least one time component". Good.

What about `P1Y`? `date_components = [('1', 'Y')]`, no T. Valid. Total = 1 * 365 * 86400.

What about `P1YT2H`? `date_components = [('1', 'Y')]`, `had_T = True`, `time_components = [('2', 'H')]`. Valid.

I think my solution is mostly correct. Let me clean it up and make sure the code is complete.

Actually, I realize I should also handle the edge case where the input is not a string. But the type hint says `s: str`, so I'll assume it's always a string. But to be safe, I could add a check.

Let me also reconsider: the problem says "Raise ValueError for any input that does not follow these rules." So I should be strict.

One thing I want to double-check: the problem says "Each number is a non-negative integer, except that the last component present may have a decimal fraction: digits, then . or ,, then digits (e.g. 1.5, 0,25)."

So the decimal format is: `digits . digits` or `digits , digits`. The number must have at least one digit before and after the separator.

My parsing handles this correctly: I first parse digits (at least one required by the initial check), then optionally parse a separator and more digits.

Let me finalize the code. I'll also make sure to handle the `M` unit correctly based on whether it's in date or time components.

Actually, I realize there might be an issue with my approach. Let me re-examine:

In the date part loop, I check `s[idx] != 'T'`. But what if `idx` goes past the end of the string? The while condition `idx < len(s) and s[idx] != 'T'` handles that.

After the date loop, I check if `s[idx] == 'T'`. But what if `idx >= len(s)`? Then we skip the T part. That's fine.

But what if after the date loop, `s[idx]` is something else (not a digit, not 'T')? Like `P1YX`? In the date loop, after parsing `1Y`, `idx` points to `X`. The while condition checks `s[idx] != 'T'`, which is true (X != T), so we enter the loop body. Then we check `if not s[idx].isdigit()` - X is not a digit, so we raise an error. Good.

What about `P1Y2`? After parsing `1Y`, `idx` points to `2`. We enter the loop, parse `2`, then check for unit. `idx` is now at the end of string. We raise "Expected unit letter". Good.

I think the solution is correct. Let me write the final version.

Wait, one more edge case: what about `P-1Y`? The `-` is only allowed at the very beginning. In my code, I check for `-` at position 0, then expect `P`. So `P-1Y` would fail because after `P`, I expect a digit or `T`, but I get `-`. The digit check would fail. Good.

What about `--1Y`? After the first `-`, I expect `P` but get `-`. Error. Good.

What about `-P1Y`? After `-`, I expect `P`, get `P`. Then parse `1Y`. Valid, returns -365*86400. Good.

I'm satisfied the solution is correct. Let me write the final clean version.