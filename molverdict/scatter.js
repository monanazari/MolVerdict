const host = $("plot"),
  renderer = new THREE.WebGLRenderer({
    antialias: true,
    alpha: true,
    preserveDrawingBuffer: true,
  });
renderer.setPixelRatio(Math.min(2, devicePixelRatio));
host.append(renderer.domElement);
const scene = new THREE.Scene(),
  cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100),
  root = new THREE.Group();
cam.position.z = 30;
scene.add(root);
const grid = new THREE.GridHelper(8, 8, 0x547495, 0x2a405a);
grid.position.y = -4;
root.add(grid);
const tags = [0, 1, 2].map((i) => {
  const a = [-4, -4, -4],
    b = a.slice();
  b[i] = 4;
  root.add(
    new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(...a),
        new THREE.Vector3(...b),
      ]),
      new THREE.LineBasicMaterial({ color: 0x80a1ca }),
    ),
  );
  const tag = document.createElement("span");
  host.append(tag);
  tag.textContent = "PC" + (i + 1);
  return [tag, new THREE.Vector3(...b)];
});
const cloud = new THREE.Points(
  new THREE.BufferGeometry(),
  new THREE.PointsMaterial({
    size: 4.3,
    vertexColors: true,
    transparent: true,
    opacity: 0.78,
    depthWrite: false,
    sizeAttenuation: false,
  }),
);
const marker = new THREE.Mesh(
  new THREE.SphereGeometry(0.14),
  new THREE.MeshBasicMaterial({
    color: 0xffffff,
    depthTest: false,
    transparent: true,
  }),
);
marker.renderOrder = 10;
root.add(cloud, marker);
function draw() {
  const w = host.clientWidth,
    h = host.clientHeight,
    r = 6.8 * Math.max(1, h / w);
  cam.left = (-r * w) / h;
  cam.right = -cam.left;
  cam.top = r;
  cam.bottom = -r;
  cam.updateProjectionMatrix();
  renderer.setSize(w, h);
  renderer.render(scene, cam);
  for (const [el, v] of tags) {
    const p = v.clone().applyMatrix4(root.matrixWorld).project(cam);
    el.style.left = ((p.x + 1) * w) / 2 + "px";
    el.style.top = ((1 - p.y) * h) / 2 + "px";
  }
}
function plot() {
  const f = $("stretch").checked ? Math.asinh : (x) => x;
  const bounds = [0, 1, 2].map((j) => {
    let lo = Infinity,
      hi = -Infinity;
    for (const r of rows) {
      const a = f(r.pc[j]);
      lo = Math.min(a, lo);
      hi = Math.max(a, hi);
    }
    return [lo, hi];
  });
  const span = Math.max(...bounds.map(([a, b]) => b - a));
  const xyz = [],
    rgb = [];
  for (const r of visible) {
    xyz.push(...r.pc.map((x, j) => (8 * (f(x) - sum(bounds[j]) / 2)) / span));
    rgb.push(...new THREE.Color(color(r.group)).toArray());
  }
  cloud.geometry.dispose();
  cloud.geometry = new THREE.BufferGeometry();
  for (const [k, v] of [
    ["position", xyz],
    ["color", rgb],
  ])
    cloud.geometry.setAttribute(k, new THREE.Float32BufferAttribute(v, 3));
  marker.visible = false;
  selected = null;
  $("detail").textContent =
    "Select a point for its ID, LogS, PC scores and SMILES.";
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
  if (!start || Math.hypot(e.clientX - start[0], e.clientY - start[1]) > 4)
    return;
  const b = host.getBoundingClientRect(),
    pos = cloud.geometry.attributes.position;
  let best = 12,
    index = -1;
  const v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(root.matrixWorld).project(cam);
    const d = Math.hypot(
      ((v.x + 1) * b.width) / 2 - e.clientX + b.left,
      ((1 - v.y) * b.height) / 2 - e.clientY + b.top,
    );
    if (d < best) {
      best = d;
      index = i;
    }
  }
  if (index < 0) return;
  selected = visible[index];
  marker.position.fromBufferAttribute(pos, index);
  marker.visible = true;
  draw();
  const r = selected;
  $("detail").textContent =
    "Row " +
    r.record +
    " · " +
    r.id +
    " · " +
    r.group +
    " · LogS " +
    fmt(r.LogS) +
    " · PC1–3 [" +
    r.pc.map(fmt).join(", ") +
    "] · " +
    r.smiles;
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
function reset() {
  cam.zoom = 1;
  root.rotation.set(0.32, -0.64, 0);
  draw();
}
$("reset").onclick = reset;
$("stretch").onchange = plot;
window.addEventListener("resize", draw);
$("restore").onclick = () =>
  ingest(
    Uint8Array.from(atob(payload), (c) => c.charCodeAt(0)),
    initial,
  );
reset();
$("restore").onclick();
