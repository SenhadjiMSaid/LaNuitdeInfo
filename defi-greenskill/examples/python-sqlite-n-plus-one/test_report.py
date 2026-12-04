import importlib.util, os, pathlib, unittest
from db import make_db

spec = importlib.util.spec_from_file_location("report", pathlib.Path(__file__).parent / os.environ.get("VARIANT", "after") / "report.py")
report = importlib.util.module_from_spec(spec); spec.loader.exec_module(report)


class ReportTest(unittest.TestCase):
    def test_small_golden(self):
        conn, _ = make_db(8, 12)
        self.assertEqual([tuple(r) for r in report.orders_by_country(conn, "DZ")],
                         [(3, "customer-5", 11.1), (7, "customer-1", 25.9), (11, "customer-5", 40.7)])

    def test_unknown_country(self):
        conn, _ = make_db(8, 12)
        self.assertEqual(list(report.orders_by_country(conn, "XX")), [])

    def test_ordering(self):
        conn, _ = make_db(50, 500)
        ids = [r[0] for r in report.orders_by_country(conn, "FR")]
        self.assertEqual(ids, sorted(ids))


if __name__ == "__main__":
    unittest.main()
