const words = await (await fetch("words.json")).json();
const box = document.querySelector("#words");
box.textContent = words.text;
box.className = words.kind;
window.automedia.registerRenderer(({ timeSeconds: t }) => {
  box.style.opacity = Math.max(0, Math.min(1, t * 2, (words.long - t) * 2));
  box.style.letterSpacing = words.kind === "title" ? `${0.02 + t * 0.004}em` : "0";
});
