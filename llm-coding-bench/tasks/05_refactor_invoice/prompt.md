Write a Python module that will be saved as `solution.py`.

Refactor the module below. Requirements:

1. `process(order)` must keep exactly the same behaviour (same results, same exceptions). The existing tests below must keep passing.
2. Split the logic into these public functions, and make `process` use them:
   - `items_subtotal(items) -> float`: sum of `price * qty`; raises `ValueError` if any `qty <= 0`.
   - `apply_coupon(amount, coupon) -> float`: returns the discounted amount; `coupon` may be `None` (no discount); raises `ValueError` for an unknown coupon.
   - `tax_rate(country) -> float`: the tax rate for a country code; unknown countries have rate `0.0`.
3. Replace the hard-coded tax logic with a module-level dict `TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}`. `tax_rate` and `process` must read it at call time, so that changing `TAX_RATES` changes their results.
4. No other module-level mutable state.

Current module:

```python
TAX = 0.19

def process(order):
    # order: dict with "items": list of {"sku", "price", "qty"}, optional "coupon" and "country"
    t = 0
    for i in order["items"]:
        if i["qty"] <= 0:
            raise ValueError("qty")
        t = t + i["price"] * i["qty"]
    if "coupon" in order:
        c = order["coupon"]
        if c == "TENOFF":
            if t >= 100:
                t = t - 10
        elif c == "HALF":
            t = t / 2
        elif c.startswith("PCT"):
            p = int(c[3:])
            t = t - t * p / 100
        else:
            raise ValueError("coupon")
    if order.get("country", "RO") == "RO":
        tax = t * TAX
    elif order.get("country") in ("DE", "FR"):
        tax = t * 0.2
    else:
        tax = 0
    return {"subtotal": round(t, 2), "tax": round(tax, 2), "total": round(t + tax, 2)}
```

Existing tests:

```python
import pytest
from solution import process

def order(*items, **kw):
    return {"items": [{"sku": s, "price": p, "qty": q} for s, p, q in items], **kw}

def test_plain():
    assert process(order(("a", 10.0, 2))) == {"subtotal": 20.0, "tax": 3.8, "total": 23.8}

def test_tenoff():
    assert process(order(("a", 60, 2), coupon="TENOFF"))["subtotal"] == 110
    assert process(order(("a", 50, 1), coupon="TENOFF"))["subtotal"] == 50

def test_half_and_pct():
    assert process(order(("a", 30, 1), coupon="HALF", country="DE"))["total"] == 18.0
    assert process(order(("a", 200, 1), coupon="PCT15", country="US")) == {"subtotal": 170.0, "tax": 0, "total": 170.0}

def test_errors():
    with pytest.raises(ValueError):
        process(order(("a", 1, 0)))
    with pytest.raises(ValueError):
        process(order(("a", 1, 1), coupon="FREE"))
```
