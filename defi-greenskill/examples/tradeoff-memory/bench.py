import importlib.util, os, pathlib
v = os.environ.get("VARIANT", "after")
spec = importlib.util.spec_from_file_location("primes", pathlib.Path(__file__).parent / v / "primes.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ranges = [(i * 40_000, i * 40_000 + 30_000) for i in range(100)]  # deterministic workload up to 4M
r = m.count_primes_in_ranges(ranges)
print(f"sum={sum(r)} first={r[:5]}")
