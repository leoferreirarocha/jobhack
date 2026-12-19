// Deterministic comparison tests. No browser or local candidate profile is needed.
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const assert = require("node:assert/strict");
const context = { document: { addEventListener() {} } };
vm.createContext(context);
vm.runInContext(
  fs.readFileSync(path.join(__dirname, "../public/review.js"), "utf8"),
  context,
);
let seed = 19;
const next = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0);
for (let n = 0; n <= 1000; n++) {
  const sample = () =>
    Array.from(
      { length: n === 1000 ? 22000 : next() % 65 },
      () => "aá—\n0123"[(next() >>> 10) % 8],
    );
  const left = sample(),
    right = sample();
  const changes = context.splitChanges(left, right);
  for (const [side, ignored] of [
    [left, "ins"],
    [right, "del"],
  ]) {
    const restored = changes
      .filter((p) => p.kind !== ignored)
      .flatMap((p) => p.items);
    assert.deepEqual(Array.from(restored), side);
  }
}
console.log(
  "Reconstructed both sources for 1,001 comparisons including 22,000 tokens.",
);
