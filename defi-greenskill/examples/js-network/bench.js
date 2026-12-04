// Benchmark entry point (same command for baseline and candidate; VARIANT=before|after).
const fs = require("node:fs");
const crypto = require("node:crypto");
const { startMockApi } = require("./mock-api");
const { invoiceTotals } = require(`./${process.env.VARIANT || "after"}/cart`);

function makeOrders(n) { // deterministic: 400 orders x 5 lines over 120 popular products
  return Array.from({ length: n }, (_, o) => ({
    id: o, lines: Array.from({ length: 5 }, (_, l) => ({ productId: (o * 7 + l * 13) % 120, qty: 1 + ((o + l) % 4) })),
  }));
}

(async () => {
  const api = await startMockApi();
  try {
    const totals = await invoiceTotals(api.base, makeOrders(400));
    const digest = crypto.createHash("sha256").update(JSON.stringify(totals)).digest("hex").slice(0, 16);
    console.log(`orders=${totals.length} sum=${totals.reduce((s, t) => s + t.total, 0).toFixed(2)} sha=${digest}`);
    if (process.env.GREENSKILL_METRICS_FILE) {
      fs.writeFileSync(process.env.GREENSKILL_METRICS_FILE,
        JSON.stringify({ http_requests: api.stats.requests, http_response_bytes: api.stats.bytes }));
    }
  } finally {
    await api.close();
  }
})();
