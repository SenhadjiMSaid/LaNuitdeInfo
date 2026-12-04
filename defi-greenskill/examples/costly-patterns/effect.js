// gs-js-effect-without-deps: a product card re-rendered 300 times by its parent (typing in a search box).
const React = require("react");
const TestRenderer = require("react-test-renderer");
const { act } = TestRenderer;
globalThis.IS_REACT_ACT_ENVIRONMENT = true;

let requests = 0, bytes = 0;
const fakeFetch = async (url) => { requests++; const body = JSON.stringify({ id: url.slice(-3), name: "Desk lamp", price: 39.9, stock: 12, description: "x".repeat(400) }); bytes += body.length; return { json: async () => JSON.parse(body) }; };

function ProductCardBefore({ id, query }) {
  const [product, setProduct] = React.useState(null);
  React.useEffect(() => { fakeFetch(`/api/products/${id}`).then(r => r.json()).then(p => setProduct(prev => (prev && prev.id === p.id ? prev : p))); });
  return React.createElement("div", null, product ? `${product.name} (${query})` : "loading");
}
function ProductCardAfter({ id, query }) {
  const [product, setProduct] = React.useState(null);
  React.useEffect(() => {
    let live = true;
    fakeFetch(`/api/products/${id}`).then(r => r.json()).then(p => { if (live) setProduct(p); });
    return () => { live = false; };
  }, [id]);
  return React.createElement("div", null, product ? `${product.name} (${query})` : "loading");
}
const Card = process.env.VARIANT === "after" ? ProductCardAfter : ProductCardBefore;

(async () => {
  let root;
  await act(async () => { root = TestRenderer.create(React.createElement(Card, { id: "042", query: "" })); });
  const text = "desk lamp with usb charger and warm white light for reading at night ".repeat(5).slice(0, Number(process.env.N || 300));
  for (let i = 1; i <= text.length; i++) {
    await act(async () => { root.update(React.createElement(Card, { id: "042", query: text.slice(0, i) })); });
  }
  const finalText = root.toJSON().children.join("");
  console.log(finalText.length, finalText.slice(0, 16));
  if (process.env.GREENSKILL_METRICS_FILE) require("fs").writeFileSync(process.env.GREENSKILL_METRICS_FILE, JSON.stringify({ http_requests: requests, http_response_bytes: bytes }));
})();
