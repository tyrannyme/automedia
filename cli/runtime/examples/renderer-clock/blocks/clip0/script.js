const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");
window.automedia.registerRenderer((context) => {
  ctx.fillStyle = "#102030";
  ctx.fillRect(0, 0, 640, 360);
  ctx.fillStyle = "rgb(255, 0, 0)";
  ctx.fillRect(context.frame * 8, 164, 32, 32);
});
