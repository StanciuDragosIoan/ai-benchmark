import pricing


def main():
    items = [{"price": 2.5, "qty": 4}]
    print(pricing.compute_invoice_total(items))


if __name__ == "__main__":
    main()
