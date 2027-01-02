// A plate that turns once while the tune plays. Its pegs are the notes in music/tune/pattern.js.
const canvas = document.querySelector("canvas");
const g = canvas.getContext("2d");
const TAU = Math.PI * 2;
const tune = "e4 ~ g4 a4 ~ c5 ~ a4 g4 ~ e4 ~ d4 ~ e4 ~ c4 ~ e4 g4 ~ a4 ~ g4 d4 ~ e4 d4 c4 ~ ~ ~".split(" ");
const pitch = ["c4", "d4", "e4", "g4", "a4", "c5"];
const pegs = ["#f2c14e", "#f08a4b", "#f4ead7", "#8cc0b0", "#f3a7a0", "#6fa8dc"];

// Drawn as if it were 1920 wide and 1080 high, whatever its size is.
function begin(width, height) {
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  const scale = Math.max(width / 1920, height / 1080);
  g.setTransform(scale, 0, 0, scale, (width - 1920 * scale) / 2, (height - 1080 * scale) / 2);
}

const away = (x, over) => (x >= 0 && x < over ? 1 - x / over : 0);

window.automedia.registerRenderer(({ timeSeconds, durationSeconds, width, height, controls }) => {
  begin(width, height);
  g.clearRect(-2000, -2000, 6000, 6000);
  const step = (timeSeconds / durationSeconds) * tune.length;
  const beat = (step / 4) % 1;
  const x = 960;
  const y = 560;
  const big = 470 * (1 + 0.012 * (1 - beat) ** 3);
  // rings go out from it with every beat
  for (const k of [0, 1, 2]) {
    const q = (beat + k) / 3;
    g.strokeStyle = `rgba(255, 238, 214, ${0.3 * (1 - q)})`;
    g.lineWidth = 16 * (1 - q) + 1;
    g.beginPath();
    g.arc(x, y, big + 20 + q * 420, 0, TAU);
    g.stroke();
  }
  g.fillStyle = "#00000030";
  g.beginPath();
  g.arc(x + 10, y + 22, big, 0, TAU);
  g.fill();
  g.fillStyle = controls.plate;
  g.beginPath();
  g.arc(x, y, big, 0, TAU);
  g.fill();
  g.lineWidth = 2;
  g.strokeStyle = "#ffffff14";
  for (let r = 176; r < 462; r += 13) {
    g.beginPath();
    g.arc(x, y, r, 0, TAU);
    g.stroke();
  }
  // light that lies on it and doesn't turn
  const shine = g.createConicGradient(-0.5, x, y);
  for (const [at, a] of [[0, 0], [0.07, 0.13], [0.14, 0], [0.5, 0], [0.57, 0.13], [0.64, 0], [1, 0]]) shine.addColorStop(at, `rgba(255,255,255,${a})`);
  g.fillStyle = shine;
  g.beginPath();
  g.arc(x, y, big, 0, TAU);
  g.fill();
  tune.forEach((n, i) => {
    if (n === "~") return;
    const p = pitch.indexOf(n);
    const since = (step - i + tune.length) % tune.length;
    const hit = away(since, 2.6);
    const a = ((i - step) / tune.length) * TAU - TAU / 4;
    const r = 212 + p * 43;
    const px = x + Math.cos(a) * r;
    const py = y + Math.sin(a) * r;
    if (hit > 0) {
      g.strokeStyle = pegs[p];
      g.globalAlpha = hit;
      g.lineWidth = 7 * hit;
      g.beginPath();
      g.arc(px, py, 20 + (1 - hit) * 74, 0, TAU);
      g.stroke();
      g.globalAlpha = 1;
    }
    g.fillStyle = pegs[p];
    g.beginPath();
    g.arc(px, py, 17 + hit ** 3 * 17, 0, TAU);
    g.fill();
  });
  g.fillStyle = controls.middle;
  g.beginPath();
  g.arc(x, y, 150, 0, TAU);
  g.fill();
  const turn = (step / tune.length) * TAU;
  g.fillStyle = "#00000022";
  for (const k of [0, 1, 2]) {
    g.beginPath();
    g.moveTo(x, y);
    g.arc(x, y, 150, k * (TAU / 3) - turn, k * (TAU / 3) + 0.55 - turn);
    g.fill();
  }
  // the hole in its middle shows what is behind it
  g.globalCompositeOperation = "destination-out";
  g.fillStyle = "#000000";
  g.beginPath();
  g.arc(x, y, 22, 0, TAU);
  g.fill();
  g.globalCompositeOperation = "source-over";
  // the comb that the pegs pass under
  g.fillStyle = "#f4ead7";
  g.beginPath();
  g.roundRect(x - 7, y - 482, 14, 296, 7);
  g.fill();
  g.beginPath();
  g.roundRect(x - 46, y - 540, 92, 74, 14);
  g.fill();
});
