def compute_invoice_total(items, tax_rate=0.0):
    """Sum of price*qty plus tax."""
    subtotal = sum(i["price"] * i["qty"] for i in items)
    return round(subtotal * (1 + tax_rate), 2)
