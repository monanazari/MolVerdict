(() => {
  const el = (id) => document.getElementById(id),
    host = el("uStage"),
    pct = (n) => (100 * n).toFixed(2) + "%",
    f = (n) => n.toFixed(3);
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
  scene.add(root);
  const grid = new THREE.GridHelper(9, 9, 0x457993, 0x294969);
  grid.position.y = -4.5;
  root.add(grid);
  const surface = new THREE.PlaneGeometry(9, 9 * Math.SQRT2);
  surface.rotateX(Math.PI / 4);
  root.add(
    new THREE.Mesh(
      surface,
      new THREE.MeshBasicMaterial({
        color: 0x84a6ff,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.13,
        depthWrite: false,
      }),
    ),
  );
  const cloud = new THREE.Points(
    new THREE.BufferGeometry(),
    new THREE.PointsMaterial({
      vertexColors: true,
      size: 5,
      sizeAttenuation: false,
      transparent: true,
      opacity: 0.85,
      depthWrite: false,
    }),
  );
  const marker = new THREE.Mesh(
    new THREE.SphereGeometry(0.14),
    new THREE.MeshBasicMaterial({
      color: 0xffffff,
      transparent: true,
      depthTest: false,
    }),
  );
  marker.renderOrder = 5;
  root.add(cloud, marker);
  const labels = [
    ["Prediction", 4.5, -4.5, -4.5],
    ["Error", -4.5, 4.5, -4.5],
    ["Radius", -4.5, -4.5, 4.5],
  ].map(([name, ...coords]) => {
    const t = document.createElement("span");
    host.append(t);
    t.textContent = name;
    t.style.cssText =
      "position:absolute;color:#cfe0ff;font:11px monospace;transform:translateX(-50%);pointer-events:none";
    return [t, new THREE.Vector3(...coords)];
  });
  function draw() {
    const w = host.clientWidth,
      h = host.clientHeight;
    if (!w || !h) return;
    const r = 7.6 * Math.max(1, (1.3 * h) / w);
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
  let shown = [],
    start;
  function pick(i) {
    marker.visible = i >= 0;
    if (i < 0) {
      el("uPick").textContent = "No matching records.";
      draw();
      return;
    }
    marker.position.fromBufferAttribute(cloud.geometry.attributes.position, i);
    const { id, g, y, p, r, miss } = shown[i];
    el("uPick").textContent =
      "Row " +
      id +
      " · " +
      g +
      " · Actual " +
      f(y) +
      " · Prediction " +
      f(p) +
      " · [" +
      f(p - r) +
      ", " +
      f(p + r) +
      "] · " +
      (miss ? "Missed" : "Covered");
    draw();
  }
  function update() {
    const d = uqData.protocols[el("uSplit").value],
      kind = el("uKind").value,
      key = kind + el("uLevel").value;
    const s = d.summary[key],
      run = d.runs[0],
      q = run.results[key].q;
    el("uRate").textContent =
      pct(s.coverage) + " / " + el("uLevel").value + "% target";
    el("uStats").textContent =
      "Split range " +
      s.limits.map(pct).join(" – ") +
      " · Mean width " +
      f(s.width) +
      " LogS";
    el("uBands").innerHTML = table(
      ["Target", "Coverage", "Width", "Score"],
      [80, 90, 95].map((n) => {
        const a = d.summary[kind + n];
        return [n + "%", pct(a.coverage), f(a.width), f(a.score)];
      }),
    );
    el("uGroups").innerHTML = table(
      ["Group", "Test N", "Coverage", "Width"],
      Object.entries(s.groups).map(([g, v]) => [
        g,
        run.results[key].groups[g]?.n ?? 0,
        pct(v.coverage),
        f(v.width),
      ]),
    );
    el("uRisk").innerHTML = table(
      ["Mean retention", "Mean MAE"],
      d.risk.map((a) => [pct(a.retained), f(a.mae)]),
    );
    const pts = d.points.map(([id, g, y, p, scale]) => {
      const r = q * (kind === "scaled" ? scale : 1),
        e = Math.abs(y - p);
      return { id, g, y, p, r, e, miss: e > r };
    });
    const xs = pts.map((a) => a.p),
      lo = Math.min(...xs),
      span = Math.max(...xs) - lo || 1;
    const top =
      Math.asinh(Math.max(...pts.map((a) => Math.max(a.e, a.r)))) || 1;
    shown = pts.filter(
      (a) =>
        (!el("uGroup").value || a.g === el("uGroup").value) &&
        (!el("uMiss").checked || a.miss),
    );
    const xyz = [],
      rgb = [];
    for (const a of shown) {
      xyz.push(
        (9 * (a.p - lo)) / span - 4.5,
        (9 * Math.asinh(a.e)) / top - 4.5,
        (9 * Math.asinh(a.r)) / top - 4.5,
      );
      rgb.push(...new THREE.Color(a.miss ? 0xff916d : 0x58dec8).toArray());
    }
    cloud.geometry.dispose();
    cloud.geometry = new THREE.BufferGeometry();
    for (const [k, v] of [
      ["position", xyz],
      ["color", rgb],
    ])
      cloud.geometry.setAttribute(k, new THREE.Float32BufferAttribute(v, 3));
    el("uCount").textContent =
      shown.length +
      " of " +
      pts.length +
      " test points visible · " +
      shown.filter((a) => a.miss).length +
      " visible misses";
    pick(shown.length ? 0 : -1);
  }
  function groups() {
    const d = uqData.protocols[el("uSplit").value];
    el("uGroup").replaceChildren(
      new Option("All groups", ""),
      ...Array.from(new Set(d.points.map((p) => p[1])))
        .sort()
        .map((g) => new Option(g, g)),
    );
    update();
  }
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
    const b = host.getBoundingClientRect(),
      v = new THREE.Vector3();
    let best = 12,
      index = -1;
    shown.forEach((a, i) => {
      v.fromBufferAttribute(cloud.geometry.attributes.position, i)
        .applyMatrix4(root.matrixWorld)
        .project(cam);
      const dist = Math.hypot(
        ((1 + v.x) * b.width) / 2 + b.left - e.clientX,
        ((1 - v.y) * b.height) / 2 + b.top - e.clientY,
      );
      if (dist < best) {
        best = dist;
        index = i;
      }
    });
    if (index >= 0) pick(index);
  };
  host.onwheel = (e) => {
    e.preventDefault();
    cam.zoom = THREE.MathUtils.clamp(
      cam.zoom * Math.exp(-e.deltaY * 0.001),
      0.5,
      12,
    );
    draw();
  };
  el("uReset").onclick = () => {
    cam.zoom = 1;
    root.rotation.set(0.28, -0.64, 0);
    draw();
  };
  el("uSave").onclick = () => {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(
      new Blob([JSON.stringify(uqData)], { type: "application/json" }),
    );
    a.download = "uncertainty.json";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  };
  el("uSplit").onchange = groups;
  for (const k of ["uGroup", "uMiss", "uKind", "uLevel"])
    el(k).onchange = update;
  window.addEventListener("resize", draw);
  el("uReset").onclick();
  groups();
})();
