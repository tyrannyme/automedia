window.automedia.registerRenderer((context) => {
  const panel = document.getElementById("panel");
  panel.style.background = String(context.controls.tint);
  panel.style.opacity = String(context.controls.gain);
  panel.style.display = context.controls.show ? "block" : "none";
  panel.textContent = String(context.controls.mode);
});
