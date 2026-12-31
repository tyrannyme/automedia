// A picture that doesn't move. All of it is in index.html.
const color = (what, c) => document.querySelector(what).setAttribute("fill", c);
window.automedia.registerRenderer(({ controls }) => {
  color("#sky", controls.sky);
  color("#hill", controls.hill);
  for (const t of document.querySelectorAll("text")) t.setAttribute("fill", controls.words);
});
