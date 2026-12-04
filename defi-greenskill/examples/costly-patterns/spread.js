// gs-js-accumulating-spread: index 6,000 products by id.
const N = Number(process.env.N || 6000);
const products = Array.from({ length: N }, (_, i) => ({ id: `p${i}`, price: (i * 37) % 1000, cat: i % 13 }));

function indexBefore(items) {
  return items.reduce((acc, p) => ({ ...acc, [p.id]: p }), {}); // copies the whole object each step
}
function indexAfter(items) {
  return items.reduce((acc, p) => { acc[p.id] = p; return acc; }, {}); // accumulator created for the reduce: safe to mutate
}
function idsBefore(items) {
  return items.filter(p => p.cat === 3).reduce((acc, p) => [...acc, p.id], []);
}
function idsAfter(items) {
  return items.filter(p => p.cat === 3).map(p => p.id);
}

const after = process.env.VARIANT === "after";
const byId = (after ? indexAfter : indexBefore)(products);
const ids = (after ? idsAfter : idsBefore)(products);
let checksum = 0;
for (const id of ids) checksum += byId[id].price;
console.log(Object.keys(byId).length, ids.length, checksum, Object.keys(byId)[N - 1]);
