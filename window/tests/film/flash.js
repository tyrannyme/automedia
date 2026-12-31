const c = document.querySelector("canvas"), g = c.getContext("2d");
window.automedia.registerRenderer(({ timeSeconds: t }) => {
  c.width = innerWidth; c.height = innerHeight;
  g.fillStyle = (t + 0.0001) % 1 < 0.1 ? "#fff" : "#123"; g.fillRect(0, 0, c.width, c.height);
});
