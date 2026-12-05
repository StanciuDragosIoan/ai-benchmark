```python
TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}


def items_subtotal(items) -> float:
    total = 0
    for item in items:
        qty = item["qty"]
        if qty <= 0:
            raise ValueError("qty")
        total += item["price"] * qty
    return total


def apply_coupon(amount, coupon) -> float:
    if coupon is None:
        return amount

    if coupon == "TENOFF":
        if amount >= 100:
            return amount - 10
        return amount

    if coupon == "HALF":
        return amount / 2

    if isinstance(coupon, str) and coupon.startswith("PCT"):
        try:
            p = int(coupon[3:])
        except ValueError:
            raise ValueError("coupon") from None
        return amount - amount * p / 100

    raise ValueError("coupon")


def tax_rate(country) -> float:
    return TAX_RATES.get(country, 0.0)


def process(order):
    amount = items_subtotal(order["items"])
    amount = apply_coupon(amount, order.get("coupon"))
    tax = amount * tax_rate(order.get("country", "RO"))

    return {
        "subtotal": round(amount, 2),
        "tax": round(tax, 2),
        "total": round(amount + tax, 2),
    }
```