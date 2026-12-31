// A planet of flat faces, made with Three.js. It turns once, so the end meets the beginning.
import * as THREE from "three";

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false });
renderer.setPixelRatio(1);
document.body.append(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color();
const camera = new THREE.PerspectiveCamera(30, 16 / 9, 0.1, 100);
camera.position.set(0, 0.7, 9.4);
camera.lookAt(0, 0, 0);
const sun = new THREE.DirectionalLight(0xfff1d6, 3.4);
scene.add(sun, new THREE.AmbientLight(0x8fa3d8, 0.75));

const chance = (n) => {
  const x = Math.sin(n * 78.233 + 1.7) * 43758.5453;
  return x - Math.floor(x);
};
// How high the ground is: a few waves over each other.
const high = (p) => {
  let sum = 0;
  let much = 0.5;
  let f = 1.35;
  for (let i = 0; i < 4; i++) {
    sum += much * Math.sin(p.x * f + i * 1.7) * Math.cos(p.y * f * 1.1 - i) * Math.sin(p.z * f + 0.6 + i * 2.3);
    sum += much * 0.45 * Math.sin((p.x + p.z) * f * 1.3 + i * 4.1);
    f *= 1.95;
    much *= 0.52;
  }
  return sum;
};

const world = new THREE.Group();
world.rotation.z = 0.32;
scene.add(world);
const ball = new THREE.IcosahedronGeometry(2, 14);
const spots = ball.attributes.position;
const heights = [];
const p = new THREE.Vector3();
for (let i = 0; i < spots.count; i++) {
  p.fromBufferAttribute(spots, i).normalize();
  const h = high(p.clone().multiplyScalar(1.6));
  heights.push(h);
  const up = h > 0.06 ? 0.05 + (h - 0.06) * 0.62 : 0;
  p.multiplyScalar(2 + up);
  spots.setXYZ(i, p.x, p.y, p.z);
}
ball.computeVertexNormals();
ball.setAttribute("color", new THREE.BufferAttribute(new Float32Array(spots.count * 3), 3));
world.add(new THREE.Mesh(ball, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.85 })));

const cloudy = new THREE.MeshStandardMaterial({ color: 0xffffff, flatShading: true, roughness: 1 });
const puff = new THREE.IcosahedronGeometry(1, 1);
const clouds = new THREE.Group();
scene.add(clouds);
for (let i = 0; i < 9; i++) {
  const one = new THREE.Group();
  for (let k = 0; k < 4; k++) {
    const m = new THREE.Mesh(puff, cloudy);
    m.position.set((k - 1.5) * 0.15, chance(i * 9 + k) * 0.05, (chance(i + k * 5) - 0.5) * 0.12);
    m.scale.setScalar(0.09 + chance(i * 3 + k) * 0.08);
    m.scale.y *= 0.7;
    one.add(m);
  }
  const a = i * 2.39996;
  const y = (chance(i + 40) - 0.5) * 1.5;
  one.position.set(Math.cos(a) * Math.sqrt(1 - (y / 2) ** 2), y / 2, Math.sin(a) * Math.sqrt(1 - (y / 2) ** 2)).multiplyScalar(2.55);
  one.lookAt(0, 0, 0);
  one.rotateX(Math.PI / 2);
  clouds.add(one);
}
const moon = new THREE.Mesh(new THREE.IcosahedronGeometry(0.34, 2), new THREE.MeshStandardMaterial({ color: 0xe9dcc2, flatShading: true, roughness: 1 }));
scene.add(moon);

const dots = new Float32Array(420 * 3);
for (let i = 0; i < 420; i++) dots.set([(chance(i) - 0.5) * 46, (chance(i + 500) - 0.5) * 26, -14 - chance(i + 900) * 6], i * 3);
const stars = new THREE.BufferGeometry();
stars.setAttribute("position", new THREE.BufferAttribute(dots, 3));
scene.add(new THREE.Points(stars, new THREE.PointsMaterial({ color: 0xf6ead0, size: 0.075, sizeAttenuation: true })));

let painted = "";
function paint(land, sea) {
  if (painted === land + sea) return;
  painted = land + sea;
  const grass = new THREE.Color(land);
  const water = new THREE.Color(sea);
  const sand = new THREE.Color("#e6cf9a");
  const rock = new THREE.Color("#8d7b6c");
  const snow = new THREE.Color("#fbf7ee");
  const c = new THREE.Color();
  // a face has one colour: that of its three corners together
  for (let i = 0; i < spots.count; i += 3) {
    const h = (heights[i] + heights[i + 1] + heights[i + 2]) / 3;
    if (h < 0.06) c.copy(water).offsetHSL(0, 0, Math.max(-0.07, h * 0.16));
    else if (h < 0.1) c.copy(sand);
    else if (h < 0.34) c.copy(grass).offsetHSL(0, 0, (chance(i) - 0.5) * 0.05);
    else if (h < 0.46) c.copy(rock);
    else c.copy(snow);
    for (let k = 0; k < 3; k++) ball.attributes.color.setXYZ(i + k, c.r, c.g, c.b);
  }
  ball.attributes.color.needsUpdate = true;
}

window.automedia.registerRenderer(({ timeSeconds, durationSeconds, width, height, controls }) => {
  renderer.setSize(width, height);
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  scene.background.set(controls.sky);
  paint(controls.land, controls.sea);
  const a = (timeSeconds / durationSeconds) * Math.PI * 2;
  const s = (controls.sun * Math.PI) / 180;
  sun.position.set(Math.sin(s) * 6, 3.2, Math.cos(s) * 6);
  world.rotation.y = a;
  clouds.rotation.set(0.1, a * 2, 0.2);
  moon.visible = controls.moon;
  moon.position.set(Math.cos(a + 0.9) * 3.5, Math.sin(a + 0.9) * 0.75 + 0.35, Math.sin(a + 0.9) * 3.1);
  moon.rotation.y = a;
  renderer.render(scene, camera);
});
