const el = (id) => document.getElementById(id);
const box = el("stage"),
  select = el("choice");
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
box.appendChild(renderer.domElement);
const scene = new THREE.Scene(),
  camera = new THREE.PerspectiveCamera(36, 1, 0.1, 500);
scene.background = new THREE.Color(0x0b1c2b);
scene.add(new THREE.HemisphereLight(0xeafaff, 0x8097ae, 1.65));
const sun = new THREE.DirectionalLight(0xfff5dc, 2.4);
sun.position.set(4, 6, 8);
scene.add(sun);
const colors = {
  H: 0xe9f1fb,
  C: 0x527699,
  O: 0xff484e,
  N: 0x4577ff,
  S: 0xffc530,
  Cl: 0x42c983,
};
const ball = new THREE.SphereGeometry(1, 36, 24),
  tube = new THREE.CylinderGeometry(0.085, 0.085, 1, 18);
const group = new THREE.Group();
scene.add(group);
const paint = (color) =>
  new THREE.MeshStandardMaterial({ color, roughness: 0.36 });
models.forEach((m, i) =>
  select.add(new Option("#" + m.record + "   " + m.key, i)),
);
function draw() {
  renderer.setSize(box.clientWidth, box.clientHeight);
  camera.aspect = box.clientWidth / box.clientHeight;
  camera.updateProjectionMatrix();
  renderer.render(scene, camera);
}
function show() {
  group.children.forEach((o) => o.material.dispose());
  group.clear();
  const m = models[select.selectedIndex],
    pts = m.atoms.map(([s, x, y, z]) => new THREE.Vector3(x, y, z));
  const center = new THREE.Box3()
    .setFromPoints(pts)
    .getCenter(new THREE.Vector3());
  pts.forEach((p, i) => {
    p.sub(center);
    const s = m.atoms[i][0],
      atom = new THREE.Mesh(ball, paint(colors[s] ?? 0xae72d9));
    atom.position.copy(p);
    atom.scale.setScalar(s === "H" ? 0.21 : 0.365);
    group.add(atom);
  });
  for (const [a, b] of m.bonds) {
    const rod = new THREE.Mesh(tube, paint(0x9ebcca)),
      d = pts[b].clone().sub(pts[a]);
    rod.position.lerpVectors(pts[a], pts[b], 0.5);
    rod.scale.y = d.length();
    rod.quaternion.setFromUnitVectors(
      new THREE.Vector3(0, 1, 0),
      d.normalize(),
    );
    group.add(rod);
  }
  group.rotation.set(0.25, -0.25, 0);
  camera.position.z =
    (Math.max(...pts.map((p) => p.length())) + 0.45) *
    3.6 *
    Math.max(1, box.clientHeight / box.clientWidth);
  el("info").textContent =
    pts.length + " atoms  /  " + m.bonds.length + " connections";
  draw();
}
box.onpointerdown = (e) => box.setPointerCapture(e.pointerId);
box.onpointermove = (e) => {
  if (box.hasPointerCapture(e.pointerId)) {
    group.rotation.y += e.movementX * 0.012;
    group.rotation.x += e.movementY * 0.012;
    draw();
  }
};
box.onwheel = (e) => {
  e.preventDefault();
  camera.position.z = THREE.MathUtils.clamp(
    camera.position.z * Math.exp(e.deltaY * 0.001),
    2,
    200,
  );
  draw();
};
select.onchange = el("reset").onclick = show;
window.addEventListener("resize", draw);
show();
