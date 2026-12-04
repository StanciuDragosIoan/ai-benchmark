import unittest
import billing
import pricing
import report


class T(unittest.TestCase):
    def test_pricing(self):
        self.assertEqual(pricing.compute_invoice_total([{"price": 2.0, "qty": 3}]), 6.0)

    def test_billing(self):
        self.assertEqual(billing.invoice_line("Bob", [{"price": 10, "qty": 1}]), "Bob: 12.00")

    def test_report(self):
        self.assertEqual(report.grand_total([[{"price": 1, "qty": 2}], [{"price": 3, "qty": 1}]]), 5.0)
