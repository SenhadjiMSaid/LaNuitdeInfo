"""Order report: keep orders whose customer is active, then render a CSV-like summary."""


def load_data(n_orders: int = 60_000, n_customers: int = 6_000):
    # Deterministic synthetic data (no randomness -> identical output on every run).
    customers = [{"id": i, "name": f"customer-{i}", "active": i % 3 != 0} for i in range(n_customers)]
    orders = [{"id": o, "customer_id": (o * 7919) % (n_customers + 500), "amount": (o * 37) % 1000 / 10}
              for o in range(n_orders)]
    return customers, orders


def active_orders_report(customers, orders):
    # GreenSkill (gs-py-list-membership-in-loop): O(1) set lookups instead of a linear scan per order.
    active_ids = {c["id"] for c in customers if c["active"]}
    # GreenSkill (gs-py-string-concat-in-loop): collect parts, join once.
    lines = []
    total = 0.0
    for order in orders:
        if order["customer_id"] in active_ids:
            lines.append(f"{order['id']};{order['customer_id']};{order['amount']:.2f}\n")
            total += order["amount"]
    return "".join(lines), round(total, 2)


if __name__ == "__main__":
    import hashlib

    report, total = active_orders_report(*load_data())
    print(f"lines={report.count(chr(10))} total={total} sha={hashlib.sha256(report.encode()).hexdigest()[:16]}")
