"""Benchmark entry point: identical command for baseline and candidate; VARIANT=before|after selects the code."""
import hashlib
import importlib.util
import os
import pathlib

variant = os.environ.get("VARIANT", "after")
spec = importlib.util.spec_from_file_location("orders", pathlib.Path(__file__).parent / variant / "orders.py")
orders = importlib.util.module_from_spec(spec)
spec.loader.exec_module(orders)

report, total = orders.active_orders_report(*orders.load_data())
print(f"lines={report.count(chr(10))} total={total} sha={hashlib.sha256(report.encode()).hexdigest()[:16]}")
