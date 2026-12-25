(() => {
  const data = benchmarkData.validation,
    rows = data.rows,
    el = (id) => document.getElementById(id);
  const pct = (x) => (100 * x).toFixed(1) + "%",
    f = (x) => x.toFixed(3);
  const host = el("spaceV"),
    renderer = new THREE.WebGLRenderer({
      alpha: true,
      antialias: true,
      preserveDrawingBuffer: true,
    });
  host.append(renderer.domElement);
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  const scene = new THREE.Scene(),
    root = new THREE.Group(),
    cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100);
  cam.position.z = 30;
  scene.add(root, new THREE.HemisphereLight(0xffffff, 0x829cc4, 2));
  const sun = new THREE.DirectionalLight(0xffffff, 2);
  sun.position.set(1, 5, 4);
  scene.add(sun);
  const grid = new THREE.GridHelper(10, 10, 0x6288a6, 0x304966);
  grid.position.y = -3;
  root.add(grid);
  const points = [],
    labels = [];
  function tag(text, x, y, z) {
    const t = document.createElement("span");
    host.append(t);
    t.textContent = text;
    t.style.cssText =
      "position:absolute;pointer-events:none;color:#b9d4eb;font:11px monospace;transform:translateX(-50%)";
    labels.push([t, new THREE.Vector3(x, y, z)]);
  }
  tag("0%", -5, -3, -5);
  tag("100%", -5, 3, -5);
  tag("0 rows", -5, -3, 5);
  tag("6,000 rows", 5, -3, 5);
  tag("Seed 0", 5, -3, -5);
  const sphere = new THREE.SphereGeometry(0.15, 20, 16);
  for (const r of rows) {
    el("vs").add(new Option("Seed " + r.seed, r.seed));
    const o = new THREE.Mesh(
      sphere,
      new THREE.MeshStandardMaterial({ color: r.empty ? 0xffab5d : 0x58ddc6 }),
    );
    o.position.set(r.n / 600 - 5, -3, (r.seed * 10) / 29 - 5);
    const stem = new THREE.Mesh(
      new THREE.CylinderGeometry(0.013, 0.013, 1, 8),
      new THREE.MeshBasicMaterial({ color: r.empty ? 0xffab5d : 0x497ba1 }),
    );
    root.add(o, stem);
    points.push({ o, stem });
  }
  function draw() {
    const w = host.clientWidth,
      h = host.clientHeight;
    if (!w || !h) return;
    const r = 6.9 * Math.max(1, (1.35 * h) / w);
    cam.left = (-r * w) / h;
    cam.right = -cam.left;
    cam.top = r;
    cam.bottom = -r;
    cam.updateProjectionMatrix();
    renderer.setSize(w, h);
    renderer.render(scene, cam);
    for (const [t, pos] of labels) {
      const p = pos.clone().applyMatrix4(root.matrixWorld).project(cam);
      t.style.left = ((p.x + 1) * w) / 2 + "px";
      t.style.top = ((1 - p.y) * h) / 2 + "px";
    }
  }
  function update() {
    const metric = el("vm").value,
      i = +el("vs").value,
      r = rows[i],
      s = data.metrics[metric],
      m = s.matched.disagreement;
    points.forEach(({ o, stem }, j) => {
      const h = 6 * rows[j][metric].flip;
      o.position.y = h - 3;
      o.scale.setScalar(i === j ? 1.8 : 1);
      o.material.emissive.setHex(i === j ? 0x777777 : 0);
      stem.scale.y = h;
      stem.position.copy(o.position);
      stem.position.y -= h / 2;
    });
    el("selectionV").textContent =
      "Seed " +
      i +
      " · " +
      r.n +
      " test rows · " +
      pct(r[metric].flip) +
      " changed winner vs. full test · " +
      r.empty +
      " empty-scaffold rows";
    el("vRate").textContent =
      pct(s.original.disagreement[0]) + " → " + pct(m[0]);
    el("vCaption").textContent =
      "Different winners across split pairs · full tests vs. 800 rows per test";
    el("vTable").innerHTML = table(
      ["Design", "Different", "τ-b", "ρ"],
      [
        ["Full", s.original],
        ["800 rows", s.matched],
        ["No empty group in test (" + s.retained + ")", s.excluding_empty_test],
      ].map(([k, v]) => [
        k,
        pct(v.disagreement[0]),
        f(v.tau_b[0]),
        f(v.spearman[0]),
      ]),
    );
    el("vRange").textContent =
      "Matched repeats · central 95% range " + pct(m[1]) + " – " + pct(m[2]);
    el("vScores").innerHTML = table(
      ["Seed " + i, "Full", "Matched mean", "Middle 95%"],
      benchmarkData.models.map((name, j) => {
        const [avg, a, b] = r[metric].matched[j];
        return [name, f(r[metric].full[j]), f(avg), f(a) + " – " + f(b)];
      }),
    );
    draw();
  }
  let start;
  host.onpointerdown = (e) => {
    host.setPointerCapture(e.pointerId);
    start = [e.clientX, e.clientY];
  };
  host.onpointermove = (e) => {
    if (host.hasPointerCapture(e.pointerId)) {
      root.rotation.y += e.movementX * 0.01;
      root.rotation.x += e.movementY * 0.01;
      draw();
    }
  };
  host.onpointerup = (e) => {
    if (!start || Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 5)
      return;
    const b = host.getBoundingClientRect();
    let best = 15;
    points.forEach(({ o }, j) => {
      const p = o.position.clone().applyMatrix4(root.matrixWorld).project(cam),
        d = Math.hypot(
          ((1 + p.x) * b.width) / 2 + b.left - e.clientX,
          ((1 - p.y) * b.height) / 2 + b.top - e.clientY,
        );
      if (d < best) {
        best = d;
        el("vs").value = j;
      }
    });
    update();
  };
  const t = data.paired,
    bands = [
      ["Rows", t.delta, t.row_ci],
      ["Scaffolds", t.delta, t.cluster_ci],
      ["Without largest · scaffolds", t.without_largest, t.reduced_ci],
    ];
  el("ciPanel").innerHTML = table(
    ["Sampling unit", "Δ MAE", "95% percentile interval", "Width"],
    bands.map(([k, d, [a, b]]) => [
      k,
      d.toFixed(4),
      a.toFixed(4) + " to " + b.toFixed(4),
      (b - a).toFixed(4),
    ]),
  );
  el("ciNote").textContent =
    t.clusters +
    " groups · largest " +
    t.largest +
    " of " +
    t.n +
    " rows · concentration equivalent to " +
    t.effective_groups.toFixed(2) +
    " equal-sized groups. Intervals are sensitive to dominant groups. Negative differences favor Ridge 1.";
  el("vm").onchange = el("vs").onchange = update;
  el("vd").onclick = () => el("saveBench").click();
  el("vr").onclick = () => {
    root.rotation.set(0.46, -0.54, 0);
    draw();
  };
  window.addEventListener("resize", draw);
  el("vr").onclick();
  update();
})();
