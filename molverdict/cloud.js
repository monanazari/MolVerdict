const $ = (id) => document.getElementById(id),
  host = $("plot");
const render3 = new THREE.WebGLRenderer({ antialias: true });
render3.setPixelRatio(Math.min(2, devicePixelRatio));
host.append(render3.domElement);
const scene = new THREE.Scene(),
  cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100);
cam.position.z = 20;
scene.background = new THREE.Color(0x091b2b);
const root = new THREE.Group();
scene.add(root);
const grid = new THREE.GridHelper(8, 8, 0x437087, 0x25445a);
grid.position.y = -4;
root.add(grid);
const tones = ["#62cbd7", "#ff8356", "#b499ff", "#ffd469", "#77e29b"];
const groups = [...new Set(rows.map((r) => r[4]))].sort();
const scheme = new Map(groups.map((g, i) => [g, tones[i % 5]]));
for (const g of groups) {
  const b = document.createElement("button");
  b.textContent = g + "  ·  " + rows.filter((r) => r[4] === g).length;
  b.style.color = scheme.get(g);
  b.onclick = () => load(g);
  $("groups").append(b);
}
const labels = [];
for (let i = 0; i < 3; i++) {
  const a = [-4, -4, -4],
    b = a.slice();
  b[i] = 4;
  root.add(
    new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([
        new THREE.Vector3(...a),
        new THREE.Vector3(...b),
      ]),
      new THREE.LineBasicMaterial({ color: 0x7197ae }),
    ),
  );
  const tag = document.createElement("span");
  host.append(tag);
  tag.textContent = ["MolWt", "LogS", "MolLogP"][i];
  labels.push([tag, new THREE.Vector3(...b)]);
}
const dot = document.createElement("canvas");
dot.width = dot.height = 32;
const ctx = dot.getContext("2d");
ctx.fillStyle = "white";
ctx.arc(16, 16, 15, 0, Math.PI * 2);
ctx.fill();
const mat = new THREE.PointsMaterial({
  size: 4.7,
  map: new THREE.CanvasTexture(dot),
  vertexColors: true,
  transparent: true,
  opacity: 0.73,
  depthWrite: false,
  sizeAttenuation: false,
});
const cloud = new THREE.Points(new THREE.BufferGeometry(), mat);
root.add(cloud);
let subset = [],
  mode = "All",
  angle = 0.84,
  tilt = 0.32;
function draw() {
  const w = host.clientWidth,
    h = host.clientHeight;
  const radius = 6.9 * Math.max(1, h / w);
  cam.left = (-radius * w) / h;
  cam.right = -cam.left;
  cam.top = radius;
  cam.bottom = -radius;
  cam.updateProjectionMatrix();
  render3.setSize(w, h);
  root.rotation.set(tilt, angle, 0, "XYZ");
  render3.render(scene, cam);
  for (const [el, v] of labels) {
    const p = v.clone().applyMatrix4(root.matrixWorld).project(cam);
    el.style.left = ((p.x + 1) * w) / 2 + "px";
    el.style.top = ((1 - p.y) * h) / 2 + "px";
  }
}
function load(filter) {
  mode = filter;
  subset = rows.filter(
    (r) =>
      filter === "All" ||
      (filter === "Tails"
        ? r[7]
        : filter === "High SD"
          ? r[6] > 1 && r[5] > threshold
          : r[4] === filter),
  );
  const scale = [1, 2, 3].map((i) => {
    const x = rows.map((r) => r[i]).sort((a, b) => a - b),
      mid = x[Math.floor(x.length / 2)],
      iqr =
        x[Math.floor(0.75 * x.length)] - x[Math.floor(0.25 * x.length)] || 1;
    const f = (v) => ($("linear").checked ? v : Math.asinh((v - mid) / iqr));
    const lo = f(x[0]),
      hi = f(x.at(-1));
    return (v) => (hi === lo ? 0 : (8 * (f(v) - lo)) / (hi - lo) - 4);
  });
  const xyz = [],
    rgb = [];
  for (const r of subset) {
    xyz.push(...scale.map((f, i) => f(r[i + 1])));
    rgb.push(...new THREE.Color(scheme.get(r[4])).toArray());
  }
  cloud.geometry.dispose();
  cloud.geometry = new THREE.BufferGeometry();
  for (const [k, v] of [
    ["position", xyz],
    ["color", rgb],
  ])
    cloud.geometry.setAttribute(k, new THREE.Float32BufferAttribute(v, 3));
  $("total").textContent =
    subset.length.toLocaleString("en-US") +
    " / " +
    rows.length.toLocaleString("en-US") +
    "   ·   " +
    filter;
  $("detail").textContent = "Point to a record to inspect its original values.";
  draw();
}
const ray = new THREE.Raycaster();
ray.params.Points.threshold = 0.08;
host.onpointerdown = (e) => host.setPointerCapture(e.pointerId);
host.onpointermove = (e) => {
  if (host.hasPointerCapture(e.pointerId)) {
    angle += e.movementX * 0.01;
    tilt += e.movementY * 0.01;
    draw();
    return;
  }
  const b = host.getBoundingClientRect();
  ray.setFromCamera(
    {
      x: (2 * (e.clientX - b.left)) / b.width - 1,
      y: 1 - (2 * (e.clientY - b.top)) / b.height,
    },
    cam,
  );
  const hit = ray.intersectObject(cloud)[0];
  if (!hit) return;
  const [i, m, y, l, g, s, n] = subset[hit.index];
  $("detail").textContent =
    "#" +
    i +
    "  ·  " +
    g +
    "   |   MolWt " +
    m.toFixed(2) +
    "   |   LogS " +
    y.toFixed(3) +
    "   |   MolLogP " +
    l.toFixed(2) +
    "   |   SD " +
    (n > 1 && s != null ? s.toFixed(3) : "—");
};
host.onwheel = (e) => {
  e.preventDefault();
  cameraScale = THREE.MathUtils.clamp(
    cameraScale * Math.exp(-e.deltaY * 0.001),
    0.5,
    6,
  );
  cam.zoom = cameraScale;
  draw();
};
let cameraScale = 1;
$("linear").onchange = () => load(mode);
$("reset").onclick = () => {
  angle = 0.84;
  tilt = 0.32;
  cam.zoom = cameraScale = 1;
  draw();
};
window.addEventListener("resize", draw);
load("All");
