def orders_by_country(conn, country):
    """Orders of customers from `country`, as (order_id, customer_name, amount), ordered by order id."""
    # GreenSkill (gs-py-db-query-in-loop): one JOIN filtered in the database replaces 1 + N lookups
    # and only matching rows leave the database. ORDER BY keeps the original ordering.
    return conn.execute(
        "SELECT o.id, c.name, o.amount FROM orders o JOIN customers c ON c.id = o.customer_id "
        "WHERE c.country = ? ORDER BY o.id", (country,)).fetchall()
