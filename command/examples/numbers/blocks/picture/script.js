// A chart in which every book is a book. What it shows is in numbers.json.
const about = await (await fetch("numbers.json")).json();
const canvas = document.querySelector("canvas");
const g = canvas.getContext("2d");
const covers = ["#e0633f", "#f0b64c", "#7fb0a5", "#d99a8b", "#4f86a3", "#efe0bf", "#a8b85c"];
const FONT = '"Segoe UI", "Noto Sans", "Helvetica Neue", Arial, sans-serif';
const FLOOR = 850;

// Drawn as if it were 1920 wide and 1080 high, whatever its size is.
function begin(width, height) {
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  const scale = Math.max(width / 1920, height / 1080);
  g.setTransform(scale, 0, 0, scale, (width - 1920 * scale) / 2, (height - 1080 * scale) / 2);
}

const chance = (n) => {
  const x = Math.sin(n * 91.7 + 4.1) * 43758.5453;
  return x - Math.floor(x);
};
const part = (t, from, long) => Math.max(0, Math.min(1, (t - from) / long));
const most = Math.max(...about.months.map((m) => m.books));

window.automedia.registerRenderer(({ timeSeconds: t, durationSeconds: long, width, height, controls }) => {
  document.body.style.background = controls.ground;
  begin(width, height);
  g.clearRect(-2000, -2000, 6000, 6000);
  const leaves = part(t, long - 0.6, 0.5) ** 2;
  g.globalAlpha = Math.min(1, part(t, 0, 0.5)) * (1 - leaves);
  g.fillStyle = controls.words;
  g.textAlign = "left";
  g.font = `700 78px ${FONT}`;
  g.fillText(about.title, 170, 190);
  const each = 1580 / about.months.length;
  const thick = Math.min(50, 520 / most);
  g.globalAlpha *= 0.35;
  g.fillRect(170, FLOOR, 1580, 4);
  about.months.forEach((m, i) => {
    const x = 170 + each * (i + 0.5);
    let y = FLOOR;
    let lies = 0;
    for (let n = 0; n < m.books; n++) {
      const seed = i * 31 + n;
      const h = thick * (0.8 + chance(seed) * 0.4);
      const w = each * (0.56 + chance(seed + 9) * 0.2);
      // they fall in from left to right, and faster and faster
      const from = 0.5 + i * 0.32 + 1.5 * (1 - (1 - n / most) ** 1.4);
      const fall = part(t, from, 0.36);
      if (fall === 0) break;
      const here = fall * fall;
      const hop = fall === 1 ? Math.max(0, Math.sin(part(t, from + 0.36, 0.16) * Math.PI)) * 6 : 0;
      if (fall === 1) lies++;
      g.save();
      g.globalAlpha = Math.min(1, fall * 2) * (1 - leaves);
      g.translate(x + (chance(seed + 5) - 0.5) * 22, y - h / 2 - (1 - here) * 190 - hop);
      g.rotate((1 - here) * (chance(seed + 2) - 0.5) * 0.5);
      g.fillStyle = covers[Math.floor(chance(seed + 3) * covers.length)];
      g.beginPath();
      g.roundRect(-w / 2, -h / 2 + 1.5, w, h - 3, 5);
      g.fill();
      g.fillStyle = "#00000026";
      g.fillRect(-w / 2 + 16, -h / 2 + 1.5, 7, h - 3);
      g.fillRect(w / 2 - 34, -h / 2 + 1.5, 7, h - 3);
      g.fillStyle = "#ffffff70";
      g.fillRect(-w * 0.16, -2, w * (0.18 + chance(seed + 6) * 0.2), 4);
      g.restore();
      y -= h;
    }
    g.globalAlpha = part(t, 0.3 + i * 0.1, 0.4) * (1 - leaves);
    g.fillStyle = controls.words;
    g.textAlign = "center";
    g.font = `400 38px ${FONT}`;
    g.fillText(m.name, x, FLOOR + 62);
    if (controls.count && lies > 0) {
      g.font = `700 58px ${FONT}`;
      g.fillText(String(lies), x, FLOOR + 134);
    }
  });
  g.globalAlpha = 1;
});
