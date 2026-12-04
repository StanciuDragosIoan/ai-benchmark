from pricing import calc_total


def grand_total(orders):
    return round(sum(calc_total(o) for o in orders), 2)
