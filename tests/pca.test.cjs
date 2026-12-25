const fs = require("node:fs"),
  vm = require("node:vm"),
  assert = require("node:assert/strict");
const context = {};
vm.runInNewContext(fs.readFileSync("molverdict/pca.js", "utf8"), context);
const keys = ["a", "b", "c", "constant"];
const data = [1, 2, 3, 4, 5].map((a) => ({
  a,
  b: a * a,
  c: Math.sin(a),
  constant: 1,
}));
const model = context.project(data, keys);
assert.equal(model.keys.length, 3);
assert.ok(Math.abs(model.weights.reduce((x, y) => x + y) - 1) < 1e-10);
const corr = context.correlations(
  keys.slice(0, 3).map((k) => data.map((r) => r[k])),
);
for (const { axis, value } of model.basis) {
  corr.forEach((row, i) =>
    assert.ok(
      Math.abs(row.reduce((s, x, j) => s + x * axis[j], 0) - axis[i] * value) <
        1e-9,
    ),
  );
}
assert.throws(() => context.project(data, ["a", "b"]));
