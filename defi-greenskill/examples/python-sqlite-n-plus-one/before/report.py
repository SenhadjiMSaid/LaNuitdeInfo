def orders_by_country(conn, country):
    """Orders of customers from `country`, as (order_id, customer_name, amount), ordered by order id."""
    result = []
    orders = conn.execute("SELECT id, customer_id, amount FROM orders ORDER BY id").fetchall()
    for order_id, customer_id, amount in orders:
        name, c_country = conn.execute("SELECT name, country FROM customers WHERE id = ?", (customer_id,)).fetchone()
        if c_country == country:
            result.append((order_id, name, amount))
    return result
