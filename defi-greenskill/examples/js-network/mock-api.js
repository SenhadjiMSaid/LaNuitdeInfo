// Local mock catalogue API. Counts requests and response bytes server-side (the ground truth).
const http = require("node:http");

const PRODUCTS = new Map(Array.from({ length: 500 }, (_, i) => [i, {
  id: i, name: `product-${i}`, price: Math.round(((i * 37) % 1000) + 99) / 100,
  description: "x".repeat(200), // realistic payload weight
}]));

function startMockApi() {
  const stats = { requests: 0, bytes: 0 };
  const server = http.createServer((req, res) => {
    stats.requests += 1;
    const url = new URL(req.url, "http://localhost");
    let body, status = 200;
    const one = url.pathname.match(/^\/products\/(\d+)$/);
    if (one) {
      const p = PRODUCTS.get(Number(one[1]));
      body = p ? JSON.stringify(p) : (status = 404, JSON.stringify({ error: "not found" }));
    } else if (url.pathname === "/products" && url.searchParams.has("ids")) {
      const ids = url.searchParams.get("ids").split(",").filter(Boolean).map(Number);
      body = JSON.stringify(ids.map((id) => PRODUCTS.get(id)).filter(Boolean));
    } else {
      status = 404; body = "{}";
    }
    stats.bytes += Buffer.byteLength(body);
    res.writeHead(status, { "content-type": "application/json" });
    res.end(body);
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () => {
    resolve({ base: `http://127.0.0.1:${server.address().port}`, stats, close: () => new Promise((r) => server.close(r)) });
  }));
}

module.exports = { startMockApi };
