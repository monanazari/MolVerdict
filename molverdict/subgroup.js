(() => {
  const data = uqData.subgroup,
    el = (id) => document.getElementById(id),
    host = el("sgStage");
  const pct = (x) => (100 * x).toFixed(2) + "%",
    range = (a) => a.map(pct).join(" – ");
  const renderer = new THREE.WebGLRenderer({
    alpha: true,
    antialias: true,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(Math.min(2, devicePixelRatio));
  host.append(renderer.domElement);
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
  const plane = new THREE.Mesh(
    new THREE.PlaneGeometry(10, 10),
    new THREE.MeshBasicMaterial({
      color: 0x9caaff,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.18,
      depthWrite: false,
    }),
  );
  plane.rotation.x = -Math.PI / 2;
  root.add(plane);
  const labels = [],
    points = [],
    keys = ["G1", "G2", "G3", "G4", "G5"];
  function tag(text, x, y, z) {
    const t = document.createElement("span");
    host.append(t);
    t.textContent = text;
    t.style.cssText =
      "position:absolute;pointer-events:none;color:#c9dcf5;font:11px monospace;transform:translateX(-50%)";
    labels.push([t, new THREE.Vector3(x, y, z)]);
  }
  const ball = new THREE.SphereGeometry(0.115, 16, 12);
  for (let i = 0; i < 20; i++)
    el("sgSeed").add(new Option("Seed " + (100 + i), i));
  keys.forEach((g, j) => {
    const z = j * 2.35 - 4.7;
    tag(g, 5.6, -3, z);
    for (let i = 0; i < 20; i++) {
      const o = new THREE.Mesh(
        ball,
        new THREE.MeshStandardMaterial({
          color: j === 3 ? 0xff9951 : 0x53dbc8,
        }),
      );
      o.position.set(-5 + (10 * i) / 19, 0, z);
      root.add(o);
      points.push({ o, i, g });
    }
  });
  tag("100%", -5, 3, -5);
  tag("50%", -5, -3, -5);
  tag("100", -5, -3, 5);
  tag("119", 5, -3, 5);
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
  let group = "G4",
    start;
  function update() {
    const target = el("sgTarget").value,
      ix = +el("sgSeed").value;
    const s =
      data.protocols[el("sgSplit").value].summary[
        el("sgMethod").value + target
      ];
    plane.position.y = 12 * (target / 100 - 0.75);
    for (const { o, i, g } of points) {
      o.position.y = 12 * (s[g].repeat[i] - 0.75);
      o.scale.setScalar(i === ix && g === group ? 2.1 : 1);
      o.material.emissive.setHex(i === ix && g === group ? 0x888888 : 0);
    }
    const span = (a) => range([Math.min(...a), Math.max(...a)]);
    el("sgPick").textContent =
      group +
      " · Seed " +
      (100 + ix) +
      " · " +
      pct(s[group].repeat[ix]) +
      " of " +
      s[group].n +
      " records covered";
    el("sgRate").textContent = pct(s.G4.coverage) + " / " + target + "% target";
    el("sgRange").textContent =
      s.G4.repeat.filter((x) => x < target / 100).length +
      " of 20 repeats below target";
    el("sgTable").innerHTML = table(
      ["Group", "N", "Mean", "Range", "Width"],
      keys.map((k) => [
        k,
        s[k].n,
        pct(s[k].coverage),
        span(s[k].repeat),
        s[k].width.toFixed(2),
      ]),
    );
    draw();
  }
  const both = Object.entries(data.protocols);
  el("sgSensitivity").innerHTML = table(
    ["Split", "G4 overall", "Empty scaffold", "Other G4", "Cluster range"],
    both.map(([p, d]) => {
      const s = d.sensitivity;
      return [
        p,
        pct(d.summary.scaled90.G4.coverage),
        pct(s.largest_coverage) + " (n=" + s.largest + ")",
        pct(s.without_largest),
        range(s.cluster_range),
      ];
    }),
  );
  el("sgReference").innerHTML = table(
    ["Group", "Covered", "Wilson interval", "p", "BH adjusted", "Power"],
    Object.entries(data.reference).map(([k, r]) => [
      k,
      r.k + " / " + r.n,
      range(r.wilson),
      r.p.toFixed(4),
      r.adjusted.toFixed(4),
      pct(r.power),
    ]),
  );
  el("sgExtra").innerHTML = table(
    [
      "Split",
      "Non-G4 mean",
      "Matched 95% range",
      "Other single omissions",
      "Always missed",
    ],
    both.map(([p, d]) => {
      const s = d.sensitivity;
      return [
        p,
        pct(s.other),
        range(s.matched_range),
        range(s.other_omissions),
        s.always_missed,
      ];
    }),
  );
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
    let best = 14;
    for (const { o, i, g } of points) {
      const p = o.position.clone().applyMatrix4(root.matrixWorld).project(cam);
      const dist = Math.hypot(
        ((1 + p.x) * b.width) / 2 + b.left - e.clientX,
        ((1 - p.y) * b.height) / 2 + b.top - e.clientY,
      );
      if (dist < best) {
        best = dist;
        el("sgSeed").value = i;
        group = g;
      }
    }
    update();
  };
  el("sgSave").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(data)], { type: "application/json" }),
    );
    a.download = "subgroup.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  el("sgReset").onclick = () => {
    root.rotation.set(0.28, -0.45, 0);
    draw();
  };
  for (const k of ["sgSeed", "sgSplit", "sgMethod", "sgTarget"])
    el(k).onchange = update;
  window.addEventListener("resize", draw);
  el("sgReset").onclick();
  update();
})();
