"""Characterisation tests: run against before/ or after/ (VARIANT env var, default after)."""
import importlib.util
import os
import pathlib
import unittest

VARIANT = os.environ.get("VARIANT", "after")
spec = importlib.util.spec_from_file_location("orders", pathlib.Path(__file__).parent / VARIANT / "orders.py")
orders = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orders)


class OrdersTest(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(orders.active_orders_report([], []), ("", 0.0))

    def test_order_and_format_preserved(self):
        customers = [{"id": 1, "active": True}, {"id": 2, "active": False}, {"id": 3, "active": True}]
        rows = [{"id": 10, "customer_id": 3, "amount": 1.5}, {"id": 11, "customer_id": 2, "amount": 9},
                {"id": 12, "customer_id": 1, "amount": 2.25}, {"id": 13, "customer_id": 99, "amount": 4}]
        self.assertEqual(orders.active_orders_report(customers, rows), ("10;3;1.50\n12;1;2.25\n", 3.75))

    def test_duplicate_customers(self):
        customers = [{"id": 1, "active": True}, {"id": 1, "active": True}]
        self.assertEqual(orders.active_orders_report(customers, [{"id": 5, "customer_id": 1, "amount": 1}]),
                         ("5;1;1.00\n", 1.0))

    def test_full_dataset_golden(self):
        report, total = orders.active_orders_report(*orders.load_data(6_000, 600))
        self.assertEqual(report.count("\n"), 2174)
        self.assertEqual(total, 108500.0)


if __name__ == "__main__":
    unittest.main()
