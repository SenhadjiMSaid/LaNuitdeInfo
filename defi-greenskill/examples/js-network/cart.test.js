// Characterisation tests, run against both variants:  node --test   (VARIANT=before|after)
const test = require("node:test");
const assert = require("node:assert");
const { startMockApi } = require("./mock-api");
const { invoiceTotals } = require(`./${process.env.VARIANT || "after"}/cart`);

test("totals, ordering and rounding are preserved", async () => {
  const api = await startMockApi();
  try {
    const orders = [
      { id: 7, lines: [{ productId: 1, qty: 2 }, { productId: 2, qty: 1 }, { productId: 1, qty: 1 }] },
      { id: 3, lines: [{ productId: 0, qty: 3 }] },
    ];
    assert.deepStrictEqual(await invoiceTotals(api.base, orders), [{ orderId: 7, total: 5.81 }, { orderId: 3, total: 2.97 }]);
  } finally { await api.close(); }
});

test("empty input", async () => {
  const api = await startMockApi();
  try { assert.deepStrictEqual(await invoiceTotals(api.base, []), []); } finally { await api.close(); }
});

test("unknown product still throws", async () => {
  const api = await startMockApi();
  try {
    await assert.rejects(invoiceTotals(api.base, [{ id: 1, lines: [{ productId: 9999, qty: 1 }] }]), /product 9999 not found/);
  } finally { await api.close(); }
});
