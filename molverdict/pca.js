// Jacobi rotations for small real symmetric matrices, with eigenvectors in columns.
function eigen(matrix) {
  const a = matrix.map((r) => r.slice()),
    n = a.length;
  const v = a.map((r, i) => r.map((_, j) => Number(i === j)));
  for (let step = 0; step < 100 * n * n; step++) {
    let p = 0,
      q = 1,
      max = 0;
    for (let i = 0; i < n; i++)
      for (let j = i + 1; j < n; j++)
        if (Math.abs(a[i][j]) > max) {
          max = Math.abs(a[i][j]);
          p = i;
          q = j;
        }
    if (max < 1e-12)
      return v
        .map((_, j) => ({ value: a[j][j], axis: v.map((r) => r[j]) }))
        .sort((a, b) => b.value - a.value);
    const t = 0.5 * Math.atan2(2 * a[p][q], a[q][q] - a[p][p]),
      c = Math.cos(t),
      s = Math.sin(t);
    function rotate(r) {
      const x = r[p],
        y = r[q];
      r[p] = c * x - s * y;
      r[q] = s * x + c * y;
    }
    a.forEach(rotate);
    v.forEach(rotate);
    for (let i = 0; i < n; i++) {
      const x = a[p][i],
        y = a[q][i];
      a[p][i] = c * x - s * y;
      a[q][i] = s * x + c * y;
    }
  }
  throw Error("PCA did not converge");
}
const sum = (x) => x.reduce((a, b) => a + b, 0),
  dot = (a, b) => a.reduce((s, x, i) => s + x * b[i], 0);
function standard(x) {
  if (x.every((v) => v === x[0])) return null;
  const mean = sum(x) / x.length,
    d = x.map((v) => v - mean),
    sd = Math.sqrt(dot(d, d) / (x.length - 1));
  return sd > 0 && Number.isFinite(sd) ? d.map((v) => v / sd) : null;
}
function correlations(cols) {
  const z = cols.map(standard);
  return z.map((a) =>
    z.map((b) => (a && b ? dot(a, b) / (a.length - 1) : null)),
  );
}
function project(rows, keys) {
  const columns = keys.map((k) => standard(rows.map((r) => r[k])));
  const valid = keys.map((_, i) => i).filter((i) => columns[i]);
  if (valid.length < 3) throw Error("Need three varying descriptor columns");
  const z = valid.map((i) => columns[i]);
  const basis = eigen(
    z.map((a) => z.map((b) => dot(a, b) / (rows.length - 1))),
  );
  const weights = basis.map((e) => e.value / z.length);
  rows.forEach((r, i) => {
    const x = z.map((c) => c[i]);
    r.pc = basis.slice(0, 3).map((e) => dot(x, e.axis));
  });
  return { weights, basis, keys: valid.map((i) => keys[i]) };
}
