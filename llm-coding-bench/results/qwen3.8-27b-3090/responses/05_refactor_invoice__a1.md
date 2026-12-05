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