import hashlib, importlib.util, os, pathlib

v = os.environ.get("VARIANT", "after")
spec = importlib.util.spec_from_file_location("tags", pathlib.Path(__file__).parent / v / "tags.py")
tags = importlib.util.module_from_spec(spec); spec.loader.exec_module(tags)
data = [f"tag-{(i * 7919) % 12_000}" for i in range(40_000)]  # deterministic, many duplicates
out = tags.unique_tags(data)
print(f"unique={len(out)} first={out[:3]} sha={hashlib.sha256(repr(out).encode()).hexdigest()[:16]}")
