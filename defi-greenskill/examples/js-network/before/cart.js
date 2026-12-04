// Computes invoice totals for a list of orders. Each order line references a product id.
async function invoiceTotals(base, orders) {
  const totals = [];
  for (const order of orders) {
    let total = 0;
    for (const line of order.lines) {
      const res = await fetch(`${base}/products/${line.productId}`);
      if (!res.ok) throw new Error(`product ${line.productId} not found`);
      const product = await res.json();
      total += product.price * line.qty;
    }
    totals.push({ orderId: order.id, total: Math.round(total * 100) / 100 });
  }
  return totals;
}

module.exports = { invoiceTotals };
