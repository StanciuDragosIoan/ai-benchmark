Let me analyze the requirements:

1. `process(order)` must keep exactly the same behaviour
2. Split into public functions:
   - `items_subtotal(items) -> float`: sum of `price * qty`; raises `ValueError` if any `qty <= 0`
   - `apply_coupon(amount, coupon) -> float`: returns the discounted amount; `coupon` may be `None` (no discount); raises `ValueError` for an unknown coupon
   - `tax_rate(country) -> float`: the tax rate for a country code; unknown countries have rate `0.0`
3. Replace hard-coded tax logic with `TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}`. `tax_rate` and `process` must read it at call time.
4. No other module-level mutable state.

Let me look at the existing behavior carefully:

- `items_subtotal`: sums `price * qty`, raises `ValueError("qty")` if any `qty <= 0`
- `apply_coupon`: 
  - If coupon is None (or not in order), no discount
  - "TENOFF": if amount >= 100, subtract 10
  - "HALF": divide by 2
  - "PCT" + number: subtract percentage
  - Otherwise: raise ValueError("coupon")
- `tax_rate`: 
  - "RO" -> 0.19
  - "DE" or "FR" -> 0.2
  - unknown -> 0.0

Wait, looking at the original code more carefully:

```python
if "coupon" in order:
    c = order["coupon"]
    if c == "TENOFF":
        ...
    elif c == "HALF":
        ...
    elif c.startswith("PCT"):
        ...
    else:
        raise ValueError("coupon")
```

So if "coupon" is not in the order dict, no coupon is applied. If it is in the dict, it must be one of the valid ones.

For `apply_coupon(amount, coupon)`:
- `coupon` may be `None` (no discount) - this handles the case where "coupon" is not in the order
- raises `ValueError` for an unknown coupon

Now for `process`:
- It should call `items_subtotal(order["items"])`
- Then call `apply_coupon(subtotal, order.get("coupon"))` - wait, but the original checks `if "coupon" in order`. If coupon is not in order, no discount. If I use `order.get("coupon")`, it returns None, and `apply_coupon` with None returns the amount unchanged. That works.

Actually wait - what if "coupon" is in the order but set to None? In the original code, `c = order["coupon"]` would be None, then `c == "TENOFF"` is False, `c == "HALF"` is False, `c.startswith("PCT")` would raise AttributeError. But the requirement says `coupon` may be `None` (no discount). So I'll treat None as no discount in `apply_coupon`.

Let me check the tests:
- `test_plain`: order with items [("a", 10.0, 2)], no coupon, no country. Default country is "RO". subtotal = 20, tax = 20*0.19 = 3.8, total = 23.8. ✓
- `test_tenoff`: 
  - order with items [("a", 60, 2)], coupon="TENOFF". subtotal before coupon = 120. After TENOFF (120 >= 100): 120-10 = 110. No country specified, so default "RO". tax = 110*0.19 = 20.9. total = 130.9. Test checks subtotal == 110. ✓
  - order with items [("a", 50, 1)], coupon="TENOFF". subtotal before coupon = 50. After TENOFF (50 < 100): stays 50. Test checks subtotal == 50. ✓
- `test_half_and_pct`:
  - order with items [("a", 30, 1)], coupon="HALF", country="DE". subtotal before coupon = 30. After HALF: 15. tax = 15*0.2 = 3. total = 18. Test checks total == 18.0. ✓
  - order with items [("a", 200, 1)], coupon="PCT15", country="US". subtotal before coupon = 200. After PCT15: 200 - 200*15/100 = 200 - 30 = 170. tax = 170*0.0 = 0. total = 170. Test checks == {"subtotal": 170.0, "tax": 0, "total": 170.0}. ✓
- `test_errors`:
  - qty=0 raises ValueError. ✓
  - coupon="FREE" raises ValueError. ✓

Now let me write the solution:

```python
TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}

def items_subtotal(items):
    t = 0
    for i in items:
        if i["qty"] <= 0:
            raise ValueError("qty")
        t = t + i["price"] * i["qty"]
    return t

def apply_coupon(amount, coupon):
    if coupon is None:
        return amount
    if coupon == "TENOFF":
        if amount >= 100:
            return amount - 10
        return amount
    elif coupon == "HALF":
        return amount / 2
    elif coupon.startswith("PCT"):
        p = int(coupon[3:])
        return amount - amount * p / 100
    else:
        raise ValueError("coupon")

def tax_rate(country):
    return TAX_RATES.get(country, 0.0)

def process(order):
    t = items_subtotal(order["items"])
    t = apply_coupon(t, order.get("coupon"))
    country = order.get("country", "RO")
    tax = t * tax_rate(country)
    return {"subtotal": round(t, 2), "tax": round(tax, 2), "total": round(t + tax, 2)}
```

Wait, let me check: in the original, the default country is "RO" when not specified. `order.get("country", "RO")` handles that. And `tax_rate("RO")` would return `TAX_RATES.get("RO", 0.0)` = 0.19. Good.

For "US" (unknown), `tax_rate("US")` returns `TAX_RATES.get("US", 0.0)` = 0.0. Good.

Let me verify the test for `test_half_and_pct` with country="DE":
- `tax_rate("DE")` = `TAX_RATES.get("DE", 0.0)` = 0.2. Good.

The requirement says "No other module-level mutable state." - `TAX_RATES` is a dict (mutable), but it's explicitly required by requirement 3. So that's the only module-level mutable state. Good.

Let me also make sure `apply_coupon` handles the case where coupon is not a string (e.g., if someone passes a non-string). The original code would fail on `c.startswith("PCT")` if c is not a string. But the requirement says "raises ValueError for an unknown coupon" - I think we can assume it's a string or None. Let me keep it simple and match the original behavior.

Actually, wait - what if coupon is not a string? In the original, `c.startswith("PCT")` would raise AttributeError. But the requirement says to raise ValueError for unknown coupon. I'll add a check or just let it be - actually, the tests only test with strings and the requirement says "coupon may be None (no discount); raises ValueError for an unknown coupon". I'll keep it as is - if it's not a string, `startswith` will raise AttributeError, which is the same as the original behavior. Actually no, the original would also raise AttributeError. So it's the same behavior. Fine.

Let me double-check: the requirement says `apply_coupon(amount, coupon) -> float`. The return type should be float. In the original, `t` starts as an int (0) and then becomes a float after multiplication. Let me make sure `items_subtotal` returns a float. Actually, `i["price"] * i["qty"]` - if price is 10.0 and qty is 2, result is 20.0 (float). If price is 60 (int) and qty is 2 (int), result is 120 (int). Hmm, but the test expects `subtotal == 110` (int comparison works with float too in Python). And `round(t, 2)` would work on both int and float.

Actually, looking at the test: `assert process(order(("a", 60, 2), coupon="TENOFF"))["subtotal"] == 110`. In Python, `110.0 == 110` is True. So it doesn't matter.

I think my solution is correct. Let me finalize it.