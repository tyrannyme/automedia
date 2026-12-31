const canvas = document.querySelector("canvas");
const g = canvas.getContext("2d");
const noise = (n) => Math.abs((Math.sin(n * 91.7) * 9301.3) % 1);
window.automedia.registerRenderer(({ timeSeconds: t, width: w, height: h }) => {
  canvas.width = w;
  canvas.height = h;
  g.scale(w / 1920, h / 1080);
  g.strokeStyle = "#d5e5f08c";
  g.lineWidth = 2;
  g.beginPath();
  for (let i = 0; i < 260; i++) {
    const x = ((noise(i) * 2100 - t * 380) % 2100 + 2100) % 2100;
    const y = ((noise(i + 500) * 1200 + t * (1300 + noise(i + 7) * 500)) % 1200) - 60;
    g.moveTo(x, y);
    g.lineTo(x - 14, y + 48);
  }
  g.stroke();
});
