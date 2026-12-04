import pricing


def main():
    items = [{"price": 2.5, "qty": 4}]
    print(pricing.calc_total(items))


if __name__ == "__main__":
    main()
