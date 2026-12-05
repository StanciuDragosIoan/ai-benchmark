```python
TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}


def items_subtotal(items) -> float:
    total = 0
    for item in items:
        qty = item["qty"]
        if qty <= 0:
            raise ValueError("qty")
        total = total + item["price"] * qty
    return float(total)


def apply_coupon(amount, coupon) -> float:
    if coupon is None:
        return float(amount)

    if coupon == "TENOFF":
        if amount >= 100:
            amount = amount - 10
        return float(amount)

    if coupon == "HALF":
        return float(amount / 2)

    if isinstance(coupon, str) and coupon.startswith("PCT"):
        p = int(coupon[3:])
        return float(amount - amount * p / 100)

    raise ValueError("coupon")


def tax_rate(country) -> float:
    for key, rate in TAX_RATES.items():
        if country == key:
            return float(rate)
    return 0.0


def process(order):
    amount = items_subtotal(order["items"])
    coupon = order["coupon"] if "coupon" in order else None
    amount = apply_coupon(amount, coupon)
    tax = amount * tax_rate(order.get("country", "RO"))

    return {
        "subtotal": round(amount, 2),
        "tax": round(tax, 2),
        "total": round(amount + tax, 2),
    }
```