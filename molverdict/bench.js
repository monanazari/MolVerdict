(() => {
  const el = (id) => document.getElementById(id),
    host = el("stageBench"),
    b = benchmarkData;
  const colors = ["#8296b8", "#66ebce", "#fcac74", "#b6a1ff"];
  const renderer = new THREE.WebGLRenderer({
    alpha: true,
    antialias: true,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  host.append(renderer.domElement);
  const scene = new THREE.Scene(),
    cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100),
    root = new THREE.Group();
  cam.position.z = 30;
  scene.add(root, new THREE.HemisphereLight(0xffffff, 0x8094af, 2));
  const light = new THREE.DirectionalLight(0xffffff, 1.9);
  light.position.set(1, 5, 4);
  scene.add(light);
  const grid = new THREE.GridHelper(10, 10, 0x526d8c, 0x314662);
  grid.position.y = -3;
  root.add(grid);
  const ball = new THREE.SphereGeometry(0.103, 12, 10),
    lines = new THREE.LineBasicMaterial({
      color: 0x769fc9,
      transparent: true,
      opacity: 0.32,
    });
  const paints = colors.map(
    (color) => new THREE.MeshStandardMaterial({ color }),
  );
  const layer = new THREE.Group();
  root.add(layer);
  let points = [],
    tags = [],
    start,
    chosen;
  function draw() {
    const w = host.clientWidth,
      h = host.clientHeight;
    if (!w || !h) return;
    const r = 6 * Math.max(1, (1.45 * h) / w);
    cam.left = (-r * w) / h;
    cam.right = -cam.left;
    cam.top = r;
    cam.bottom = -r;
    cam.updateProjectionMatrix();
    renderer.setSize(w, h);
    renderer.render(scene, cam);
    for (const [tag, pos] of tags) {
      const p = pos.clone().applyMatrix4(root.matrixWorld).project(cam);
      tag.style.left = ((p.x + 1) * w) / 2 + "px";
      tag.style.top = ((1 - p.y) * h) / 2 + "px";
    }
  }
  function tag(text, x, y, z) {
    const t = document.createElement("span");
    t.textContent = text;
    t.style.cssText =
      "position:absolute;font:11px monospace;pointer-events:none;color:#b8d5f5;transform:translate(-50%,0)";
    host.append(t);
    tags.push([t, new THREE.Vector3(x, y, z)]);
  }
  function pick(obj) {
    if (chosen) chosen.scale.setScalar(1);
    chosen = obj;
    obj.scale.setScalar(1.9);
    el("pickBench").textContent = obj.name;
    draw();
  }
  function update() {
    const p = el("protocol").value,
      m = el("metric").value,
      s = b.summary[p][m],
      runs = b.trials.filter((t) => t.protocol === p);
    const values = runs.flatMap((t) => t[m]),
      min = Math.min(...values),
      max = Math.max(...values);
    layer.children.filter((o) => o.isLine).forEach((o) => o.geometry.dispose());
    layer.clear();
    points = [];
    tags.forEach(([t]) => t.remove());
    tags = [];
    runs.forEach((t, i) => {
      const path = t[m].map((val, j) => {
        const obj = new THREE.Mesh(ball, paints[j]);
        obj.position.set(
          -5 + (10 * i) / (runs.length - 1),
          -3 + (6 * (val - min)) / (max - min || 1),
          -4.5 + 3 * j,
        );
        obj.name =
          "Seed " +
          t.seed +
          "  /  " +
          b.models[j] +
          "  /  " +
          m.toUpperCase() +
          " " +
          val.toFixed(5) +
          "  /  " +
          t.n +
          " test rows";
        layer.add(obj);
        points.push(obj);
        return obj.position;
      });
      layer.add(
        new THREE.Line(new THREE.BufferGeometry().setFromPoints(path), lines),
      );
    });
    tag("Seed 0", -5, -3, 5);
    tag("Seed 29", 5, -3, 5);
    tag(max.toFixed(2), -5, 3, -4.5);
    tag(min.toFixed(2), -5, -3, -4.5);
    el("barsBench").innerHTML = b.models
      .map((n, i) => '<span style="color:' + colors[i] + '">● ' + n + "</span>")
      .join("");
    el("rateBench").textContent =
      ((100 * s.different_winners) / s.pairs).toFixed(1) + "%";
    el("ranksBench").textContent =
      s.different_winners +
      " / " +
      s.pairs +
      " pairs differ in winner · τ-b " +
      s.tau_b?.toFixed(3) +
      " · ρ " +
      s.spearman?.toFixed(3);
    el("summaryBench").innerHTML = table(
      ["Model", "Mean " + m.toUpperCase(), "Wins"],
      b.models.map((n, i) => [n, s.mean[i].toFixed(5), s.wins[i]]),
    );
    el("runsBench").innerHTML = table(
      ["Seed", "Test N", ...b.models],
      runs.map((t) => [t.seed, t.n, ...t[m].map((x) => x.toFixed(5))]),
    );
    const ns = runs.map((t) => t.n);
    el("sizesBench").textContent =
      "Test rows per split: " +
      Math.min(...ns) +
      "–" +
      Math.max(...ns) +
      " · 30 seeds";
    pick(points[1]);
  }
  const t = b.paired;
  el("testBench").textContent =
    "Ridge 1 minus Ridge 1000: " +
    t.delta_mae.toFixed(4) +
    " LogS · 95% bootstrap CI [" +
    t.ci95.map((x) => x.toFixed(4)).join(", ") +
    "] · dz " +
    t.dz?.toFixed(3) +
    " · two-sided p " +
    t.p.toPrecision(3) +
    ". Conditional on this split only.";
  el("methodsBench").textContent =
    b.n +
    " rows · excluded CSV records " +
    b.excluded.join(", ") +
    " · " +
    b.scaffolds +
    " scaffolds, largest " +
    b.largest_group +
    " rows. Hold out 20% of rows or scaffold groups (rounded down). Standardize training data only. Fixed paired comparison uses " +
    t.n +
    " test rows, " +
    t.draws +
    " bootstrap draws and as many paired sign flips. Benchmark stays tied to the original input, independent of PCA filters. SHA-256 " +
    b.sha256;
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
    if (!start || Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 4)
      return;
    const rect = host.getBoundingClientRect();
    let best = 15,
      obj;
    for (const o of points) {
      const v = o.position.clone().applyMatrix4(root.matrixWorld).project(cam);
      const d = Math.hypot(
        ((1 + v.x) * rect.width) / 2 + rect.left - e.clientX,
        ((1 - v.y) * rect.height) / 2 + rect.top - e.clientY,
      );
      if (d < best) {
        best = d;
        obj = o;
      }
    }
    if (obj) pick(obj);
  };
  el("saveBench").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(b, null, 2)], { type: "application/json" }),
    );
    a.download = "benchmark.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  el("homeBench").onclick = () => {
    root.rotation.set(0.39, -0.47, 0);
    draw();
  };
  el("metric").onchange = el("protocol").onchange = update;
  window.addEventListener("resize", draw);
  el("homeBench").onclick();
  update();
})();
