// Computes invoice totals for a list of orders. Each order line references a product id.
// GreenSkill (gs-js-http-in-loop): deduplicate product ids and fetch them with ONE batch request
// instead of one request per order line. Behaviour preserved: same totals, same order, and a
// missing product still throws the same error.
async function invoiceTotals(base, orders) {
  const ids = [...new Set(orders.flatMap((o) => o.lines.map((l) => l.productId)))];
  const products = new Map();
  if (ids.length > 0) {
    const res = await fetch(`${base}/products?ids=${ids.join(",")}`);
    if (!res.ok) throw new Error(`batch lookup failed: ${res.status}`);
    for (const p of await res.json()) products.set(p.id, p);
  }
  const totals = [];
  for (const order of orders) {
    let total = 0;
    for (const line of order.lines) {
      const product = products.get(line.productId);
      if (!product) throw new Error(`product ${line.productId} not found`);
      total += product.price * line.qty;
    }
    totals.push({ orderId: order.id, total: Math.round(total * 100) / 100 });
  }
  return totals;
}

module.exports = { invoiceTotals };
