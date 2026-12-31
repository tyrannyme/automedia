// The words are in index.html. Their letters fall in one by one, and fruit rolls in under them.
const canvas = document.querySelector("canvas");
const g = canvas.getContext("2d");
const TAU = Math.PI * 2;
const FLOOR = 905;
const letters = [];
for (const line of document.querySelectorAll("h1 span")) {
  const text = line.textContent;
  line.textContent = "";
  for (const c of text) {
    const one = document.createElement("i");
    one.textContent = c;
    line.append(one);
    letters.push(one);
  }
}
const ink = "#23352c";
const fruits = [
  { r: 92, skin: "#e8702a", shade: "#cf5716", leaf: true, dots: true },
  { r: 74, skin: "#d33f34", shade: "#b32c29", star: true },
  { r: 66, skin: "#f2c12e", shade: "#dda31a", long: 1.28 },
  { r: 100, skin: "#7ba23f", shade: "#5f8630", stem: true },
  { r: 56, skin: "#7a3b69", shade: "#602a52", stem: true },
  { r: 84, skin: "#e8702a", shade: "#cf5716", leaf: true, dots: true },
  { r: 62, skin: "#d33f34", shade: "#b32c29", star: true },
  { r: 70, skin: "#f2c12e", shade: "#dda31a", long: 1.28 },
  { r: 88, skin: "#b8433a", shade: "#97322f", stem: true },
];

// Drawn as if it were 1920 wide and 1080 high, whatever its size is.
function begin(width, height) {
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  const scale = Math.max(width / 1920, height / 1080);
  g.setTransform(scale, 0, 0, scale, (width - 1920 * scale) / 2, (height - 1080 * scale) / 2);
}

const out = (x) => 1 - (1 - x) ** 3;
const part = (t, from, long) => Math.max(0, Math.min(1, (t - from) / long));
// Falls, goes a little too far, and comes back.
const drop = (x) => (x >= 1 ? 1 : 1 - Math.cos(x * 7.4) * Math.exp(-x * 5.2) * (1 - x));

function draw(f, x, turn) {
  g.save();
  g.fillStyle = "#00000018";
  g.beginPath();
  g.ellipse(x, FLOOR + 6, f.r * 1.02, 13, 0, 0, TAU);
  g.fill();
  g.translate(x, FLOOR - f.r);
  g.rotate(turn);
  g.scale(f.long ?? 1, 1);
  g.fillStyle = f.skin;
  g.beginPath();
  g.arc(0, 0, f.r, 0, TAU);
  g.fill();
  // the shade stays below, however it turns
  g.save();
  g.clip();
  g.rotate(-turn);
  g.fillStyle = f.shade;
  g.beginPath();
  g.arc(0, 0, f.r * 1.05, 0, TAU);
  g.arc(-f.r * 0.22, -f.r * 0.26, f.r * 1.02, 0, TAU, true);
  g.fill();
  g.restore();
  if (f.dots) {
    g.fillStyle = f.shade;
    for (let i = 0; i < 12; i++) {
      const a = i * 2.4;
      const d = f.r * 0.24 * Math.sqrt(i);
      g.beginPath();
      g.arc(Math.cos(a) * d, Math.sin(a) * d, 2.6, 0, TAU);
      g.fill();
    }
  }
  g.fillStyle = "#2f6b45";
  if (f.star) {
    g.beginPath();
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * TAU;
      const d = i % 2 ? f.r * 0.14 : f.r * 0.52;
      g.lineTo(Math.cos(a) * d, -f.r * 0.72 + Math.sin(a) * d * 0.5);
    }
    g.fill();
  }
  if (f.leaf || f.stem) {
    g.strokeStyle = ink;
    g.lineWidth = 8;
    g.lineCap = "round";
    g.beginPath();
    g.moveTo(0, -f.r * 0.88);
    g.quadraticCurveTo(4, -f.r * 1.08, 14, -f.r * 1.2);
    g.stroke();
  }
  if (f.leaf) {
    g.beginPath();
    g.moveTo(8, -f.r * 1.04);
    g.quadraticCurveTo(f.r * 0.5, -f.r * 1.5, f.r * 0.92, -f.r * 1.12);
    g.quadraticCurveTo(f.r * 0.5, -f.r * 0.86, 8, -f.r * 1.04);
    g.fill();
  }
  g.restore();
}

window.automedia.registerRenderer(({ timeSeconds: t, durationSeconds: long, width, height, controls }) => {
  document.body.style.background = controls.ground;
  document.body.style.color = controls.words;
  document.body.style.fontSize = `${Math.max(width / 1920, height / 1080) * 100}px`;
  const leaves = long - 0.75;
  letters.forEach((l, i) => {
    const here = drop(part(t, 0.1 + i * 0.055, 0.85));
    const gone = part(t, leaves + i * 0.012, 0.42) ** 2;
    l.style.transform = `translateY(${(here - 1) * 9 + gone * 11}em) rotate(${(1 - here) * (i % 2 ? 24 : -24) + gone * 14}deg)`;
  });
  begin(width, height);
  g.clearRect(-2000, -2000, 6000, 6000);
  const n = Math.round(controls.fruit);
  let wide = 0;
  for (const f of fruits.slice(0, n)) wide += f.r * 2 * (f.long ?? 1) + 14;
  let x = 960 - wide / 2;
  fruits.slice(0, n).forEach((f, i) => {
    const half = f.r * (f.long ?? 1);
    x += half + 7;
    // the first to come is the one that lies farthest away
    const here = out(part(t, 0.35 + i * 0.09, 1.7));
    const gone = part(t, leaves - 0.25 + (n - i) * 0.03, 0.95) ** 2.2;
    const way = (1 - here) * 2300 - gone * 2600;
    draw(f, x + way, way / f.r + (i % 3) * 0.12 - 0.1);
    x += half + 7;
  });
});
