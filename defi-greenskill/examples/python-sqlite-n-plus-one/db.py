"""Deterministic SQLite fixture with a query counter (sqlite3 trace callback = ground truth)."""
import sqlite3


def make_db(n_customers: int = 2_000, n_orders: int = 20_000):
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, country TEXT NOT NULL);
        CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id), amount REAL NOT NULL);
    """)
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?)",
                     [(i, f"customer-{i}", ("FR", "DZ", "MA", "TN")[i % 4]) for i in range(n_customers)])
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?)",
                     [(o, (o * 7919) % n_customers, (o * 37) % 1000 / 10) for o in range(n_orders)])
    conn.commit()
    counter = {"queries": 0}

    def trace(stmt: str) -> None:
        if stmt.lstrip().upper().startswith("SELECT"):
            counter["queries"] += 1

    conn.set_trace_callback(trace)
    return conn, counter
