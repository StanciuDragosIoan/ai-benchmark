import pytest
import solution
from solution import apply_coupon, items_subtotal, process, tax_rate


def order(*items, **kw):
    return {"items": [{"sku": s, "price": p, "qty": q} for s, p, q in items], **kw}


# --- the tests given in the prompt ---
def test_plain():
    assert process(order(("a", 10.0, 2))) == {"subtotal": 20.0, "tax": 3.8, "total": 23.8}


def test_tenoff():
    assert process(order(("a", 60, 2), coupon="TENOFF"))["subtotal"] == 110
    assert process(order(("a", 50, 1), coupon="TENOFF"))["subtotal"] == 50


def test_half_and_pct():
    assert process(order(("a", 30, 1), coupon="HALF", country="DE"))["total"] == 18.0
    assert process(order(("a", 200, 1), coupon="PCT15", country="US")) == {"subtotal": 170.0, "tax": 0, "total": 170.0}


def test_errors():
    with pytest.raises(ValueError):
        process(order(("a", 1, 0)))
    with pytest.raises(ValueError):
        process(order(("a", 1, 1), coupon="FREE"))


# --- hidden checks of the refactor ---
def test_items_subtotal():
    assert items_subtotal([{"sku": "a", "price": 2.5, "qty": 4}, {"sku": "b", "price": 1, "qty": 1}]) == 11
    assert items_subtotal([]) == 0
    with pytest.raises(ValueError):
        items_subtotal([{"sku": "a", "price": 1, "qty": -1}])


def test_apply_coupon():
    assert apply_coupon(100, None) == 100
    assert apply_coupon(100, "TENOFF") == 90
    assert apply_coupon(99.99, "TENOFF") == 99.99
    assert apply_coupon(80, "HALF") == 40
    assert apply_coupon(80, "PCT25") == 60
    with pytest.raises(ValueError):
        apply_coupon(10, "BOGUS")


def test_tax_rate():
    assert tax_rate("RO") == 0.19
    assert tax_rate("DE") == 0.2
    assert tax_rate("FR") == 0.2
    assert tax_rate("US") == 0.0


def test_tax_rates_dict():
    assert solution.TAX_RATES == {"RO": 0.19, "DE": 0.2, "FR": 0.2}


def test_tax_rates_read_at_call_time(monkeypatch):
    monkeypatch.setitem(solution.TAX_RATES, "DE", 0.5)
    monkeypatch.setitem(solution.TAX_RATES, "US", 0.1)
    assert tax_rate("DE") == 0.5
    assert process(order(("a", 10, 1), country="DE"))["tax"] == 5.0
    assert process(order(("a", 10, 1), country="US"))["tax"] == 1.0
    monkeypatch.setitem(solution.TAX_RATES, "RO", 0.0)
    assert process(order(("a", 10, 1)))["tax"] == 0


def test_process_uses_helpers(monkeypatch):
    # Not checked for apply_coupon: the prompt also asks to keep `coupon=None` raising,
    # which apply_coupon(None) cannot do, so bypassing it there is a valid reading.
    monkeypatch.setattr(solution, "items_subtotal", lambda items: 7.0)
    assert process(order(("a", 10, 1), country="US"))["subtotal"] == 7.0


def test_behaviour_preserved_more():
    assert process(order(("a", 10, 1), country="FR")) == {"subtotal": 10, "tax": 2.0, "total": 12.0}
    assert process(order(("a", 33.333, 3), coupon="PCT10")) == {"subtotal": 90.0, "tax": 17.1, "total": 107.1}
    assert process(order(("a", 0.1, 3), country="XX"))["total"] == 0.3
    with pytest.raises(ValueError):
        process(order(("a", 1, 1), coupon="PCTx"))
