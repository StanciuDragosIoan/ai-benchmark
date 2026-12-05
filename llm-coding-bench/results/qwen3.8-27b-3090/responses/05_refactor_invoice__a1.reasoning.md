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
  - If coupon is None, return amount unchanged
  - "TENOFF": if amount >= 100, subtract 10
  - "HALF": divide by 2
  - "PCT" + number: subtract percentage
  - Otherwise: raise ValueError("coupon")
- `tax_rate`: 
  - "RO" -> 0.19
  - "DE" or "FR" -> 0.2
  - unknown -> 0.0

Now let me look at the `process` function:
- It gets items, computes subtotal
- If "coupon" in order, applies coupon (note: it checks `"coupon" in order`, not `order.get("coupon")`)
- For country: `order.get("country", "RO")` - defaults to "RO"
- Returns dict with rounded values

Wait, let me re-read the coupon logic. In the original:
```python
if "coupon" in order:
    c = order["coupon"]
```

So if "coupon" key exists in order, it applies the coupon. If the key doesn't exist, no coupon. But what if `order["coupon"]` is None? Let me check... In the original code, if `c = order["coupon"]` is None, then `c == "TENOFF"` is False, `c == "HALF"` is False, `c.startswith("PCT")` would raise AttributeError. So the original code would crash if coupon is None but the key exists.

But the requirement says: `apply_coupon(amount, coupon) -> float`: returns the discounted amount; `coupon` may be `None` (no discount); raises `ValueError` for an unknown coupon.

So `apply_coupon` should handle `coupon=None` by returning the amount unchanged. This is a slight behavior change from the original (which would crash), but the requirement explicitly says coupon may be None. Since the tests don't test this case, and the requirement explicitly states this behavior, I'll implement it as specified.

Actually wait - let me re-read. The requirement says `process` must keep exactly the same behaviour. But it also says `apply_coupon` should handle None. Let me think about this...

In the original code, if `"coupon" in order` is True and `order["coupon"]` is None, it would crash with AttributeError. But the requirement says `apply_coupon` should handle None. Since the tests don't test this case, and the requirement explicitly says to handle None in `apply_coupon`, I'll implement it that way. The `process` function can check if coupon is present and not None before calling `apply_coupon`, or it can just pass it through.

Actually, let me re-read the requirement: "coupon may be None (no discount)". This means `apply_coupon(amount, None)` should return `amount`. And in `process`, if the coupon key is present but None, it should be treated as no discount. This is a slight behavior change but the requirement explicitly asks for it.

Let me now write the code:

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
    if "coupon" in order:
        t = apply_coupon(t, order["coupon"])
    country = order.get("country", "RO")
    tax = t * tax_rate(country)
    return {"subtotal": round(t, 2), "tax": round(tax, 2), "total": round(t + tax, 2)}
```

Let me verify against the tests:

1. `test_plain`: order with item ("a", 10.0, 2), no coupon, no country
   - items_subtotal: 10.0 * 2 = 20.0
   - No coupon
   - country defaults to "RO", tax_rate("RO") = 0.19
   - tax = 20.0 * 0.19 = 3.8
   - result: {"subtotal": 20.0, "tax": 3.8, "total": 23.8} ✓

2. `test_tenoff`: 
   - order(("a", 60, 2), coupon="TENOFF"): subtotal = 120, coupon TENOFF, 120 >= 100, so 120-10=110. subtotal=110 ✓
   - order(("a", 50, 1), coupon="TENOFF"): subtotal = 50, coupon TENOFF, 50 < 100, so 50. subtotal=50 ✓

3. `test_half_and_pct`:
   - order(("a", 30, 1), coupon="HALF", country="DE"): subtotal=30, HALF -> 15, tax_rate("DE")=0.2, tax=3.0, total=18.0 ✓
   - order(("a", 200, 1), coupon="PCT15", country="US"): subtotal=200, PCT15 -> 200-30=170, tax_rate("US")=0.0, tax=0, total=170.0 ✓

4. `test_errors`:
   - order(("a", 1, 0)): items_subtotal raises ValueError("qty") ✓
   - order(("a", 1, 1), coupon="FREE"): apply_coupon raises ValueError("coupon") ✓

All tests pass. Let me also check requirement 4: "No other module-level mutable state." The only module-level variable is `TAX_RATES` which is a dict (mutable), but it's explicitly required by requirement 3. So that's fine.

The code looks good. Let me finalize it.