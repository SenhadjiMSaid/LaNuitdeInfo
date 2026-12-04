import importlib.util, os, pathlib, unittest
spec = importlib.util.spec_from_file_location("primes", pathlib.Path(__file__).parent / os.environ.get("VARIANT", "after") / "primes.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

class PrimesTest(unittest.TestCase):
    def test_known(self):
        self.assertEqual(m.count_primes_in_ranges([(0, 10), (10, 20), (0, 2), (2, 3), (5, 5), (0, 100)]), [4, 4, 0, 1, 0, 25])
    def test_empty(self):
        self.assertEqual(m.count_primes_in_ranges([]), [])

if __name__ == "__main__":
    unittest.main()
