from pricing import compute_invoice_total


def grand_total(orders):
    return round(sum(compute_invoice_total(o) for o in orders), 2)
