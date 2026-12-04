from pricing import compute_invoice_total


def invoice_line(customer, items):
    return f"{customer}: {compute_invoice_total(items, 0.2):.2f}"
