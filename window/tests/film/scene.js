// One scene of "The paper boat". scene.json says which.
const look = await (await fetch("scene.json")).json();
const canvas = document.querySelector("canvas");
const g = canvas.getContext("2d");
const TAU = Math.PI * 2;

function noise(n) {
  const x = Math.sin(n * 127.1) * 43758.5453;
  return x - Math.floor(x);
}
function swell(x, t, k) {
  const calm = look.wild;
  return (
    Math.sin(x * 0.0042 + t * (0.7 + k * 0.13) + k * 2.1) * (9 + k * 5) * calm +
    Math.sin(x * 0.011 - t * (1.1 + k * 0.1) + k * 4.7) * (3 + k * 1.6) * calm
  );
}
function cloud(x, y, s, c) {
  g.fillStyle = c;
  g.beginPath();
  for (const [a, b, r] of [[-78, 10, 30], [-40, -10, 42], [8, -26, 54], [60, -6, 44], [98, 12, 28]]) {
    g.moveTo(x + a * s + r * s, y + b * s);
    g.arc(x + a * s, y + b * s, r * s, 0, TAU);
  }
  g.rect(x - 80 * s, y + 6 * s, 180 * s, 34 * s);
  g.fill();
}
function boat(x, y, turn, s) {
  g.save();
  g.translate(x, y);
  g.rotate(turn);
  g.scale(s, s);
  const p = (c, ...q) => {
    g.fillStyle = c;
    g.beginPath();
    q.forEach(([a, b], i) => (i ? g.lineTo(a, b) : g.moveTo(a, b)));
    g.closePath();
    g.fill();
  };
  p(look.paper[1], [0, -118], [60, 16], [-60, 16]);
  p(look.paper[0], [0, -118], [6, 16], [-60, 16]);
  p(look.paper[0], [-128, -34], [-52, 12], [52, 12], [128, -34], [82, 46], [-82, 46]);
  p(look.paper[2], [0, 12], [128, -34], [82, 46], [0, 46]);
  p(look.paper[1], [-128, -34], [-52, 12], [-82, 46]);
  g.restore();
}

window.automedia.registerRenderer(({ timeSeconds: t, width: w, height: h }) => {
  if (canvas.width !== w || canvas.height !== h) {
    canvas.width = w;
    canvas.height = h;
  }
  g.setTransform(w / 1920, 0, 0, h / 1080, 0, 0);
  const line = 610;
  const sky = g.createLinearGradient(0, 0, 0, line);
  look.sky.forEach((c, i) => sky.addColorStop(i / (look.sky.length - 1), c));
  g.fillStyle = sky;
  g.fillRect(0, 0, 1920, 1080);
  if (look.stars) {
    for (let i = 0; i < 130; i++) {
      g.globalAlpha = 0.25 + 0.7 * Math.abs(Math.sin(t * (0.4 + noise(i)) + i));
      g.fillStyle = "#fff";
      const s = 1.5 + noise(i + 9) * 2.5;
      g.fillRect(noise(i + 1) * 1920, noise(i + 4) * 560, s, s);
    }
    g.globalAlpha = 1;
  }
  const [lx, ly, lr, lc] = look.light;
  const y = ly + look.falls * t;
  const glow = g.createRadialGradient(lx, y, lr * 0.4, lx, y, lr * 7);
  glow.addColorStop(0, lc + "88");
  glow.addColorStop(1, lc + "00");
  g.fillStyle = glow;
  g.fillRect(0, 0, 1920, line);
  g.fillStyle = lc;
  g.beginPath();
  g.arc(lx, y, lr, 0, TAU);
  g.fill();
  if (look.stars) {
    g.fillStyle = look.sky[0];
    g.beginPath();
    g.arc(lx + lr * 0.45, y - lr * 0.2, lr * 0.86, 0, TAU);
    g.fill();
  }
  look.clouds.forEach(([x, cy, s, c], i) => cloud(((x + t * look.wind * (1 + i * 0.2) + 300) % 2520) - 300, cy, s, c));
  if (look.land) {
    g.fillStyle = look.land[0];
    g.beginPath();
    g.moveTo(1100, line);
    g.bezierCurveTo(1330, 480, 1500, 520, 1640, 430);
    g.bezierCurveTo(1760, 380, 1850, 420, 1920, 390);
    g.lineTo(1920, line);
    g.fill();
    g.fillStyle = "#f4efe4";
    g.beginPath();
    g.moveTo(1652, 440);
    g.lineTo(1664, 236);
    g.lineTo(1704, 236);
    g.lineTo(1716, 440);
    g.fill();
    g.fillStyle = look.land[1];
    g.fillRect(1658, 330, 52, 36);
    g.fillRect(1656, 214, 56, 24);
    g.beginPath();
    g.moveTo(1656, 192);
    g.lineTo(1684, 164);
    g.lineTo(1712, 192);
    g.fill();
    g.fillStyle = "#ffe9a8";
    g.fillRect(1664, 192, 40, 22);
  }
  for (let k = 0; k < 6; k++) {
    if (k === 3) {
      const x = 960 + Math.sin(t * 0.23) * 110 + look.drift * t;
      const top = line + 150 + swell(x, t, 3);
      const turn = Math.atan2(swell(x + 70, t, 3) - swell(x - 70, t, 3), 140) * 1.25;
      boat(x, top - 24, turn, 1.5);
    }
    const base = line + k * k * 9 + k * 26;
    const fill = g.createLinearGradient(0, base - 30, 0, base + 260);
    fill.addColorStop(0, look.sea[k][0]);
    fill.addColorStop(1, look.sea[k][1]);
    g.fillStyle = fill;
    g.beginPath();
    g.moveTo(0, 1080);
    for (let x = 0; x <= 1920; x += 16) g.lineTo(x, base + swell(x, t, k));
    g.lineTo(1920, 1080);
    g.fill();
    g.strokeStyle = look.foam;
    g.lineWidth = 1.5 + k * 0.5;
    g.beginPath();
    for (let x = 0; x <= 1920; x += 16) g[x ? "lineTo" : "moveTo"](x, base + swell(x, t, k));
    g.stroke();
  }
  if (look.flash && ((t > 3.2 && t < 3.3) || (t > 3.42 && t < 3.6) || (t > 7.1 && t < 7.2))) {
    g.fillStyle = "#e6efffb0";
    g.fillRect(0, 0, 1920, 1080);
  }
});
