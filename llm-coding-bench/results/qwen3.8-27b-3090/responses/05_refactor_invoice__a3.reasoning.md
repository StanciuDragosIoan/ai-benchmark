Let me analyze the requirements:

1. `process(order)` must keep exactly the same behaviour
2. Split into public functions:
   - `items_subtotal(items) -> float`: sum of `price * qty`; raises `ValueError` if any `qty <= 0`
   - `apply_coupon(amount, coupon) -> float`: returns the discounted amount; `coupon` may be `None` (no discount); raises `ValueError` for an unknown coupon
   - `tax_rate(country) -> float`: the tax rate for a country code; unknown countries have rate `0.0`
3. Replace hard-coded tax logic with `TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}`. `tax_rate` and `process` must read it at call time.
4. No other module-level mutable state.

Let me look at the current behavior:

- `items_subtotal`: sums `price * qty`, raises `ValueError("qty")` if any `qty <= 0`
- `apply_coupon`: 
  - If coupon is None (not in order), no discount
  - "TENOFF": if t >= 100, t = t - 10
  - "HALF": t = t / 2
  - "PCT" prefix: p = int(c[3:]), t = t - t * p / 100
  - else: raise ValueError("coupon")
- `tax_rate`:
  - "RO" -> 0.19
  - "DE" or "FR" -> 0.2
  - else -> 0.0

Now let me think about the `apply_coupon` function. The requirement says `coupon` may be `None` (no discount). So if `coupon` is `None`, return `amount` unchanged.

For `tax_rate(country)`: reads from `TAX_RATES` dict. If country is in the dict, return the rate. Otherwise return 0.0.

Wait, looking at the original code:
- `order.get("country", "RO")` - default is "RO"
- If country is "RO": tax = t * TAX (0.19)
- If country is "DE" or "FR": tax = t * 0.2
- Else: tax = 0

So the default country is "RO". In the refactored version, `process` should use `order.get("country", "RO")` and then call `tax_rate(country)`.

Let me check the tests:
- `test_plain`: no country specified, so default "RO", tax = 20 * 0.19 = 3.8 ✓
- `test_tenoff`: no country, default "RO"
- `test_half_and_pct`: country="DE" -> tax rate 0.2; country="US" -> tax rate 0.0
- `test_errors`: qty=0 raises ValueError; coupon="FREE" raises ValueError

Now let me write the refactored code:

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

Wait, let me check requirement 4: "No other module-level mutable state." `TAX_RATES` is a dict (mutable), but it's explicitly required by requirement 3. So that's fine. There's no other mutable state.

Let me verify the tests pass:

1. `test_plain`: `order(("a", 10.0, 2))` -> items = [{"sku": "a", "price": 10.0, "qty": 2}]
   - `items_subtotal`: 10.0 * 2 = 20.0
   - `apply_coupon(20.0, None)`: returns 20.0
   - country = "RO" (default), tax_rate("RO") = 0.19
   - tax = 20.0 * 0.19 = 3.8
   - result: {"subtotal": 20.0, "tax": 3.8, "total": 23.8} ✓

2. `test_tenoff`: 
   - `order(("a", 60, 2), coupon="TENOFF")`: items subtotal = 120, apply_coupon(120, "TENOFF") = 110 ✓
   - `order(("a", 50, 1), coupon="TENOFF")`: items subtotal = 50, apply_coupon(50, "TENOFF") = 50 (since 50 < 100) ✓

3. `test_half_and_pct`:
   - `order(("a", 30, 1), coupon="HALF", country="DE")`: subtotal = 30, apply_coupon(30, "HALF") = 15, tax_rate("DE") = 0.2, tax = 3.0, total = 18.0 ✓
   - `order(("a", 200, 1), coupon="PCT15", country="US")`: subtotal = 200, apply_coupon(200, "PCT15") = 200 - 200*15/100 = 200 - 30 = 170, tax_rate("US") = 0.0, tax = 0, total = 170.0 ✓

4. `test_errors`:
   - `order(("a", 1, 0))`: items_subtotal raises ValueError("qty") ✓
   - `order(("a", 1, 1), coupon="FREE")`: apply_coupon(1, "FREE") raises ValueError("coupon") ✓

All tests pass. The solution looks correct.

One thing to note: the requirement says `tax_rate` and `process` must read `TAX_RATES` at call time. Since `TAX_RATES` is a module-level dict and we access it via `TAX_RATES.get(...)` inside the function, it will read the current value at call time. If someone modifies `TAX_RATES["RO"] = 0.25`, the next call to `tax_rate("RO")` will return 0.25. ✓

Also, `process` calls `tax_rate(country)` which reads from `TAX_RATES`, so it also reads at call time. ✓

The solution is complete and correct.