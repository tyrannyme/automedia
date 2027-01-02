// Round tiles that turn, one after another, like a wave. The end meets the beginning.
const canvas = document.querySelector("canvas");
const g = canvas.getContext("2d");
const TAU = Math.PI * 2;

// Drawn as if it were 1920 wide and 1080 high, whatever its size is.
function begin(width, height) {
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }
  const scale = Math.max(width / 1920, height / 1080);
  g.setTransform(scale, 0, 0, scale, (width - 1920 * scale) / 2, (height - 1080 * scale) / 2);
}

const chance = (x, y) => {
  const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453;
  return n - Math.floor(n);
};
const turn = (x) => (x < 0.5 ? 8 * x ** 4 : 1 - (-2 * x + 2) ** 4 / 2);

function half(x, y, r, a, c) {
  g.fillStyle = c;
  g.beginPath();
  g.arc(x, y, r, a, a + Math.PI);
  g.fill();
}

window.automedia.registerRenderer(({ timeSeconds, durationSeconds, width, height, controls }) => {
  begin(width, height);
  const colors = [controls.one, controls.two, controls.three, controls.four];
  const rows = Math.round(controls.rows);
  const z = 1080 / rows;
  const cols = Math.ceil(1920 / z / 2) * 2 + 1;
  const left = 960 - (cols * z) / 2;
  const t = (timeSeconds / durationSeconds) * 2;
  for (let j = 0; j < rows; j++)
    for (let i = 0; i < cols; i++) {
      const c = Math.floor(chance(i, j) * 4);
      const x = left + (i + 0.5) * z;
      const y = (j + 0.5) * z;
      g.fillStyle = colors[c];
      g.fillRect(x - z / 2 - 0.5, y - z / 2 - 0.5, z + 1, z + 1);
      // each turns half way round twice, so it ends as it began
      const late = ((i + j) / (cols + rows)) * 0.62;
      let a = Math.floor(chance(j + 7, i) * 4) * (TAU / 4);
      for (const k of [0, 1]) a += turn(Math.max(0, Math.min(1, (t - k - late) / 0.38))) * Math.PI;
      const next = colors[(c + 1 + Math.floor(chance(i + 3, j) * 3)) % 4];
      const last = colors.find((q) => q !== colors[c] && q !== next);
      half(x, y, z / 2 + 0.4, a, next);
      if (chance(i, j + 11) > 0.45) half(x, y, z / 2 + 0.4, a + Math.PI, last);
      if (chance(i + 5, j + 2) > 0.5) half(x, y, z / 4, a + Math.PI, next === last ? colors[c] : next);
    }
});
