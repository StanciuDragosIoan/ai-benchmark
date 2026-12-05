TAX_RATES = {"RO": 0.19, "DE": 0.2, "FR": 0.2}


def items_subtotal(items):
    total = 0
    for item in items:
        if item["qty"] <= 0:
            raise ValueError("qty")
        total = total + item["price"] * item["qty"]
    return total


def apply_coupon(amount, coupon):
    if coupon is None:
        return amount
    if coupon == "TENOFF":
        return amount - 10 if amount >= 100 else amount
    if coupon == "HALF":
        return amount / 2
    if coupon.startswith("PCT"):
        pct = int(coupon[3:])
        return amount - amount * pct / 100
    raise ValueError("coupon")


def tax_rate(country):
    return TAX_RATES.get(country, 0.0)


def process(order):
    t = items_subtotal(order["items"])
    if "coupon" in order:
        t = apply_coupon(t, order["coupon"])
    tax = t * tax_rate(order.get("country", "RO"))
    return {"subtotal": round(t, 2), "tax": round(tax, 2), "total": round(t + tax, 2)}
