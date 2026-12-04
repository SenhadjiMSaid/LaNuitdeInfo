import hashlib, importlib.util, json, os, pathlib
from db import make_db

v = os.environ.get("VARIANT", "after")
spec = importlib.util.spec_from_file_location("report", pathlib.Path(__file__).parent / v / "report.py")
report = importlib.util.module_from_spec(spec); spec.loader.exec_module(report)
conn, counter = make_db()
counter["queries"] = 0
rows = report.orders_by_country(conn, "DZ")
print(f"rows={len(rows)} sha={hashlib.sha256(repr(rows).encode()).hexdigest()[:16]}")
if os.environ.get("GREENSKILL_METRICS_FILE"):
    json.dump({"sql_queries": counter["queries"]}, open(os.environ["GREENSKILL_METRICS_FILE"], "w"))
