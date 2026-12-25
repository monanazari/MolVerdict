const $ = (id) => document.getElementById(id),
  palette = ["#58c8ec", "#ff936c", "#ac98ff", "#ffd26a", "#4de2b5"];
const esc = (s) =>
  String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const fmt = (x) => (x == null ? "—" : x.toFixed(2)),
  pct = (x) => (100 * x).toFixed(2) + "%",
  num = (x) => (x?.trim() && Number.isFinite(+x) ? +x : null);
const features = [
  "MolWt",
  "MolLogP",
  "TPSA",
  "NumHDonors",
  "NumHAcceptors",
  "NumRotatableBonds",
  "RingCount",
  "HeavyAtomCount",
];
let rows,
  visible,
  model,
  groups,
  series,
  hash,
  nameOf,
  limits,
  excluded,
  comparison,
  summary,
  cor,
  selected;
function stats(set) {
  const a = set.map((r) => r.LogS).sort((a, b) => a - b),
    n = a.length;
  function quant(q) {
    const i = (n - 1) * q,
      j = Math.floor(i);
    return a[j] + (i - j) * ((a[j + 1] ?? a[j]) - a[j]);
  }
  const avg = sum(a) / n,
    sd = n > 1 ? Math.sqrt(sum(a.map((y) => (y - avg) ** 2)) / (n - 1)) : null;
  const q1 = quant(0.25),
    q3 = quant(0.75),
    iqr = q3 - q1;
  const repeat = set.filter(
    (r) => Number.isInteger(r.n) && r.n >= 2 && r.sd != null && r.sd >= 0,
  );
  return {
    n,
    avg,
    sd,
    q1,
    q3,
    iqr,
    median: quant(0.5),
    lo: a.find((x) => x >= q1 - 1.5 * iqr),
    hi: a
      .slice()
      .reverse()
      .find((x) => x <= q3 + 1.5 * iqr),
    repeat: repeat.length,
    high: repeat.filter((r) => r.sd > 0.5).length,
  };
}
const svg = (w, h, data) =>
  '<svg viewBox="0 0 ' + w + " " + h + '">' + data + "</svg>";
const label = (x, y, s) =>
  '<text text-anchor="middle" x="' +
  x +
  '" y="' +
  y +
  '">' +
  esc(s) +
  "</text>";
const table = (heads, body) =>
  "<table><tr>" +
  heads.map((h) => "<th>" + esc(h) + "</th>").join("") +
  "</tr>" +
  body
    .map(
      (r) =>
        "<tr>" + r.map((v) => "<td>" + esc(v) + "</td>").join("") + "</tr>",
    )
    .join("") +
  "</table>";
function color(g) {
  return palette[groups.indexOf(g) % palette.length];
}
function histogram() {
  const n = +$("bins").value,
    [lo, hi] = limits,
    b = Array(n).fill(0),
    step = (hi - lo) / n;
  visible.forEach(
    (r) => b[Math.min(n - 1, Math.floor((r.LogS - lo) / step))]++,
  );
  $("count").textContent = n;
  const max = Math.max(...b);
  $("hist").innerHTML = svg(
    440,
    214,
    b
      .map((v, i) => {
        const h = (156 * v) / max;
        return (
          '<rect fill="#5edac4" rx="2" x="' +
          (22 + (i * 396) / n) +
          '" y="' +
          (178 - h) +
          '" width="' +
          (396 / n - 1.7) +
          '" height="' +
          h +
          '"><title>' +
          fmt(lo + i * step) +
          " to " +
          fmt(lo + (i + 1) * step) +
          " • " +
          v +
          "</title></rect>"
        );
      })
      .join("") +
      label(22, 201, fmt(lo)) +
      label(418, 201, fmt(hi)) +
      label(220, 201, "LogS") +
      label(30, 14, max),
  );
}
function compare() {
  const [lo, hi] = limits,
    w = Math.max(700, groups.length * 105),
    y = (x) => 205 - (184 * (x - lo)) / (hi - lo);
  let art = "";
  for (let i = 0; i < 5; i++) {
    const v = lo + (i * (hi - lo)) / 4;
    art +=
      '<path stroke="#283951" d="M56 ' +
      y(v) +
      " H" +
      w +
      '"/>' +
      label(27, y(v) + 4, fmt(v));
  }
  comparison = groups.map((g, i) => {
    const set = rows.filter((r) => r.group === g),
      s = stats(set),
      x = 52 + ((w - 52) * (i + 0.5)) / groups.length;
    const bw = Math.max(
      (hi - lo) / 100,
      1.06 * (s.sd || 0) * set.length ** -0.2,
    );
    const density = Array.from({ length: 101 }, (_, j) =>
      set.reduce(
        (a, r) =>
          a +
          Math.exp(-0.5 * ((lo + (j * (hi - lo)) / 100 - r.LogS) / bw) ** 2),
        0,
      ),
    );
    const half = density.map(
      (d) =>
        (d / Math.max(...density)) *
        Math.min(52, ((w - 52) / groups.length) * 0.4),
    );
    const points = (sign) =>
      half.map((d, j) => x + sign * d + "," + (205 - (184 * j) / 100));
    art +=
      '<polygon fill="' +
      color(g) +
      '" fill-opacity=".4" stroke="' +
      color(g) +
      '" points="' +
      points(1).concat(points(-1).reverse()).join(" ") +
      '"/><path stroke="white" d="M' +
      x +
      " " +
      y(s.lo) +
      "V" +
      y(s.hi) +
      '"/><rect fill="#0b182c" stroke="white" x="' +
      (x - 9) +
      '" y="' +
      y(s.q3) +
      '" width="18" height="' +
      (y(s.q1) - y(s.q3)) +
      '"/><path stroke="white" stroke-width="3" d="M' +
      (x - 10) +
      " " +
      y(s.median) +
      'h20"/>' +
      label(x, 228, g);
    return { group: g, ...s, bandwidth: bw };
  });
  $("violin").innerHTML = svg(w, 242, art);
  $("compare").innerHTML = table(
    [
      "Group",
      "N",
      "Mean",
      "Median",
      "SD",
      "Q1",
      "Q3",
      "IQR",
      "Repeat SD > 0.5 / eligible",
    ],
    comparison.map((s) => [
      s.group,
      s.n,
      ...[s.avg, s.median, s.sd, s.q1, s.q3, s.iqr].map(fmt),
      s.high + " / " + s.repeat,
    ]),
  );
}
function refresh() {
  const i = +$("filter").value;
  visible = i < 0 ? rows : rows.filter((r) => r.group === groups[i]);
  summary = stats(visible);
  const s = summary;
  $("cards").innerHTML = [
    ["Visible records", s.n.toLocaleString("en-US"), "Complete numeric rows"],
    ["Median LogS", fmt(s.median), "Central observation"],
    ["IQR · LogS", fmt(s.iqr), "Middle 50% spread"],
    [
      "Repeat SD > 0.5",
      s.repeat ? pct(s.high / s.repeat) : "—",
      s.high + " of " + s.repeat + " eligible",
    ],
  ]
    .map(
      ([a, b, c]) =>
        "<section>" +
        a +
        "<strong>" +
        b +
        "</strong><small>" +
        c +
        "</small></section>",
    )
    .join("");
  const names = ["LogS", ...model.keys];
  cor = correlations(names.map((k) => visible.map((r) => r[k])));
  $("heat").innerHTML =
    "<table><tr><th></th>" +
    names
      .map(
        (n) =>
          "<th>" +
          ({
            NumHDonors: "HBD",
            NumHAcceptors: "HBA",
            NumRotatableBonds: "RotB",
            HeavyAtomCount: "HAC",
            RingCount: "Rings",
          }[n] || n) +
          "</th>",
      )
      .join("") +
    "</tr>" +
    cor
      .map(
        (row, j) =>
          "<tr><th>" +
          names[j] +
          "</th>" +
          row
            .map(
              (v, k) =>
                '<td title="' +
                names[j] +
                " × " +
                names[k] +
                '" style="background:rgba(' +
                (v < 0 ? "240,103,87" : "32,185,158") +
                "," +
                Math.abs(v) * 0.81 +
                ')">' +
                fmt(v) +
                "</td>",
            )
            .join("") +
          "</tr>",
      )
      .join("") +
    "</table>";
  histogram();
  plot();
}
async function ingest(bytes, title) {
  try {
    const parsed = Papa.parse(
      new TextDecoder("utf-8", { fatal: true }).decode(bytes),
      {
        header: true,
        skipEmptyLines: "greedy",
        transformHeader: (h) => h.trim(),
      },
    );
    if (parsed.errors.length || parsed.meta.renamedHeaders)
      throw Error("Check CSV quoting, unique headers and field counts.");
    const headers = parsed.meta.fields,
      keys = features.filter((k) => headers.includes(k)),
      targets = ["Solubility", "LogS", "Y"].filter((k) => headers.includes(k));
    if (targets.length !== 1)
      throw Error("Expected exactly one target: Solubility, LogS or Y.");
    const data = parsed.data
      .map((r, i) => ({
        record: i + 1,
        id: r.ID || String(i + 1),
        smiles: r.SMILES || "",
        group: r.Group?.trim() || "Unknown",
        n: num(r.Occurrences),
        sd: num(r.SD),
        LogS: num(r[targets[0]]),
        ...Object.fromEntries(keys.map((k) => [k, num(r[k])])),
      }))
      .filter((r) => r.LogS != null && keys.every((k) => r[k] != null));
    if (data.length < 4 || data.length > 100000)
      throw Error("Use 4–100,000 complete records.");
    const gs = [...new Set(data.map((r) => r.group))].sort();
    if (gs.length > 20) throw Error("Use at most 20 quality groups.");
    const digest = Array.from(
      new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
    )
      .map((x) => x.toString(16).padStart(2, "0"))
      .join("");
    model = project(data, keys);
    rows = data;
    groups = gs;
    hash = digest;
    nameOf = title;
    excluded = parsed.data.length - data.length;
    if ($("bench")) $("bench").hidden = hash !== benchmarkData.sha256;
    if ($("validation")) $("validation").hidden = hash !== benchmarkData.sha256;
    if ($("uq")) $("uq").hidden = hash !== uqData.sha256;
    if ($("subgroup")) $("subgroup").hidden = hash !== uqData.sha256;
    const ys = data.map((r) => r.LogS).sort((a, b) => a - b);
    limits = [ys[0], ys.at(-1)];
    if (limits[0] === limits[1]) limits[1]++;
    $("error").textContent = "";
    $("name").textContent = title + "  /  Solubility analysis";
    $("meta").textContent =
      parsed.data.length.toLocaleString("en-US") +
      " source rows  ·  " +
      excluded +
      " excluded  ·  " +
      model.keys.length +
      " standardized descriptors  ·  Local analysis";
    $("hash").textContent = "SHA-256 " + digest;
    $("filter").replaceChildren(
      new Option("All groups", "-1"),
      ...groups.map((g, i) => new Option(g, String(i))),
    );
    $("legend").innerHTML = groups
      .map(
        (g) => '<span style="color:' + color(g) + '">● ' + esc(g) + "</span>",
      )
      .join("");
    $("explained").textContent =
      "PC1–3 capture " +
      pct(sum(model.weights.slice(0, 3))) +
      " of descriptor variance. LogS and group labels are excluded from PCA.";
    $("scree").innerHTML = svg(
      440,
      150,
      model.weights
        .map((v, i) => {
          const w = 420 / model.keys.length,
            x = 10 + w * i,
            h = (102 * v) / model.weights[0];
          return (
            '<rect fill="' +
            (i < 3 ? "#a699ff" : "#405374") +
            '" x="' +
            x +
            '" y="' +
            (124 - h) +
            '" width="' +
            (w - 6) +
            '" height="' +
            h +
            '" rx="3"/>' +
            label(x + w / 2 - 3, 118 - h, (100 * v).toFixed(1) + "%") +
            label(x + w / 2 - 3, 142, "PC" + (i + 1))
          );
        })
        .join(""),
    );
    $("axes").innerHTML = table(
      ["Feature", "PC1", "PC2", "PC3"],
      model.keys.map((k, i) => [
        k,
        ...model.basis.slice(0, 3).map((e) => fmt(e.axis[i])),
      ]),
    );
    compare();
    refresh();
  } catch (e) {
    $("error").textContent = e.message;
  }
}
$("filter").onchange = refresh;
$("bins").oninput = histogram;
$("file").onchange = async (e) => {
  const f = e.target.files[0];
  if (f) await ingest(await f.arrayBuffer(), f.name);
  e.target.value = "";
};
$("exportData").onclick = () => {
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob(
      [
        JSON.stringify(
          {
            version: "0.8.0",
            nameOf,
            hash,
            excluded,
            filter: $("filter").selectedOptions[0].text,
            summary,
            comparison,
            model,
            correlationColumns: ["LogS", ...model.keys],
            cor,
            selected,
          },
          null,
          2,
        ),
      ],
      { type: "application/json" },
    ),
  );
  link.download = "MolVerdict-research.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
