"""gs-py-array-grow-in-loop: build a daily sales table from 3,000 order batches."""
import os
import numpy as np
import pandas as pd

N = int(os.environ.get("N", 3000))
AFTER = os.environ.get("VARIANT") == "after"


def batch(i):
    return {"order_id": i, "store": i % 17, "amount": round((i * 7919) % 10000 / 100, 2), "qty": 1 + i % 5}


if AFTER:
    df = pd.DataFrame([batch(i) for i in range(N)])            # build once
    totals = np.fromiter((b["amount"] * b["qty"] for b in map(batch, range(N))), dtype=float, count=N)
else:
    df = pd.DataFrame(columns=["order_id", "store", "amount", "qty"])
    totals = np.array([])
    for i in range(N):
        b = batch(i)
        df = pd.concat([df, pd.DataFrame([b])], ignore_index=True)   # copies all previous rows
        totals = np.append(totals, b["amount"] * b["qty"])          # copies the whole array
df = df.astype({"order_id": "int64", "store": "int64", "amount": "float64", "qty": "int64"})
print(len(df), round(df.groupby("store")["amount"].sum().sum(), 2), round(float(totals.sum()), 2), df.dtypes.astype(str).tolist())
