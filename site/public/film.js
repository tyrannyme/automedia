// The film: Four chords from Automedia's gallery on the front, the code that draws it on the back.
import { turn, PITCH, HALF, REACH } from "./hold.js";

const W = 1280,
  H = 720,
  BEAT = 0.5,
  BAR = 2,
  LONG = 8;
export const FIRST = [
  { name: "Am7", color: "#A855F7" },
  { name: "Fmaj7", color: "#3B82F6" },
  { name: "Cmaj7", color: "#22C55E" },
  { name: "G7", color: "#F97316" },
];

// site/gallery/beat/script.js, with its clock coming from this page
export function picture(ctx, t, chords) {
  const bar = Math.floor(t / BAR) % chords.length;
  const chord = chords[bar];
  const sinceBeat = t % BEAT;
  const kick = Math.exp(-sinceBeat * 9);
  const sinceBar = t % BAR;
  ctx.fillStyle = "#0a0a0a";
  ctx.fillRect(0, 0, W, H);
  const glow = ctx.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, 420 + kick * 120);
  glow.addColorStop(0, `${chord.color}${Math.round(40 + kick * 60).toString(16)}`);
  glow.addColorStop(1, "#0a0a0a00");
  ctx.fillStyle = glow;
  ctx.fillRect(0, 0, W, H);
  for (let i = 0; i < 4; i += 1) {
    const age = sinceBeat + i * BEAT;
    ctx.strokeStyle = `rgba(245,245,245,${Math.max(0, 0.32 - age * 0.18)})`;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.arc(W / 2, H / 2, 120 + age * 520, 0, Math.PI * 2);
    ctx.stroke();
  }
  const scale = 1 + kick * 0.06;
  ctx.save();
  ctx.translate(W / 2, H / 2);
  ctx.scale(scale, scale);
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.font = "500 200px Poppins";
  ctx.fillStyle = "#f5f5f5";
  ctx.globalAlpha = Math.min(1, sinceBar * 8);
  ctx.fillText(chord.name, 0, 0);
  ctx.restore();
  ctx.globalAlpha = 1;
  const steps = 16,
    left = 240,
    width = W - 480;
  const step = Math.floor((t % (BAR * 2)) / (BEAT / 2));
  for (let i = 0; i < steps; i += 1) {
    const x = left + (width / steps) * i + 4,
      on = i === step % steps;
    ctx.fillStyle = on ? chord.color : i % 2 === 0 ? "#2e2e2e" : "#1c1c1c";
    ctx.beginPath();
    ctx.roundRect(x, H - 120, width / steps - 8, on ? 36 : 24, 6);
    ctx.fill();
  }
  ctx.textBaseline = "alphabetic";
  ctx.font = '400 22px "DM Mono"';
  ctx.textAlign = "left";
  ctx.fillStyle = "#a3a3a3";
  ctx.fillText("120 BPM · 4/4", 60, 70);
  ctx.textAlign = "right";
  ctx.fillText(`BAR ${bar + 1} · BEAT ${Math.floor(sinceBar / BEAT) + 1}`, W - 60, 70);
  ctx.textAlign = "left";
  for (const [i, c] of chords.entries()) {
    ctx.fillStyle = i === bar ? c.color : "#525252";
    ctx.fillText(c.name, 60 + i * 110, H - 56);
  }
}

const esc = (s) => s.replace(/[&<>"]/g, (c) => "&#" + c.charCodeAt() + ";");
const line = (n, code, live = "", kind = "") =>
  `<div class="${kind}"><i>${n}</i><code>${code}</code><b data-live="${live}"></b></div>`;
export const back = (chords) =>
  `<header><span>script.js</span><span>Change a word or a colour</span></header>` +
  line(11, "const chords = [") +
  chords
    .map((c, i) =>
      line(
        12 + i,
        `  { name: "<input class="name" data-i="${i}" value="${esc(c.name)}" maxlength="9" size="9" spellcheck="false" autocomplete="off" aria-label="Word ${i + 1}">", color: "<label><input type="color" data-i="${i}" value="${c.color}" aria-label="Colour ${i + 1}"><span>${c.color}</span></label>" },`,
        "chord" + i,
        "chord",
      ),
    )
    .join("") +
  line(16, "];") +
  line(18, "window.automedia.registerRenderer(({ timeSeconds: t }) => {", "t", "more gap") +
  line(19, "  const bar = Math.floor(t / BAR) % chords.length;", "bar", "more") +
  line(20, "  const chord = chords[bar];", "chord", "more") +
  line(21, "  const sinceBeat = t % BEAT;", "beat", "more") +
  line(22, "  const kick = Math.exp(-sinceBeat * 9);", "kick", "more");

// The code again, drawn: this is what the floor shows back when the panel is turned over.
function drawn(g, chords, now) {
  g.fillStyle = "#121216";
  g.fillRect(0, 0, 640, 360);
  g.font = '400 14px "DM Mono"';
  g.fillStyle = "#c9c9cf";
  chords.forEach((c, i) => {
    g.fillStyle = i === now ? "#fff" : "#a9a9b0";
    g.fillText(`{ name: "${c.name}", color: "`, 74, 103 + i * 22);
    g.fillStyle = c.color;
    g.fillText(c.color, 330, 103 + i * 22);
  });
  g.fillStyle = "#a9a9b0";
  for (let i = 0; i < 5; i++) g.fillRect(66, 208 + i * 22, [380, 330, 180, 190, 260][i], 6);
}
export const HW = 1.14,
  HH = (HW * 9) / 16,
  HD = 0.03;
const s = Math.sin(PITCH),
  c = Math.cos(PITCH),
  view = (v) => [v[0], c * v[1] - s * v[2], s * v[1] + c * v[2]];
// Lays part of the page on a panel in the room: `box` is the square around it, `slab` the panel.
export function lay(box, slab, q, at) {
  const unit = box.clientWidth / 2 / REACH;
  box.style.perspective = (REACH / HALF) * unit + "px";
  box.style.setProperty("--w", 2 * HW * unit + "px");
  box.style.setProperty("--t", 2 * HD * unit + "px");
  const x = view(turn(q, [1, 0, 0])),
    y = view(turn(q, [0, 1, 0])),
    z = view(turn(q, [0, 0, 1])),
    p = view(at);
  slab.style.transform = `translate(-50%,-50%) matrix3d(${[x[0], -x[1], x[2], 0, -y[0], y[1], -y[2], 0, z[0], -z[1], z[2], 0, p[0] * unit, -p[1] * unit, p[2] * unit, 1].map((v) => v.toFixed(5))})`;
}
// Where the panel's middle is when it stands on the floor
export const stand = (q, floor) => {
  const [x, y, z] = [
    [1, 0, 0],
    [0, 1, 0],
    [0, 0, 1],
  ].map((v) => Math.abs(turn(q, v)[1]));
  return [0, floor + x * HW + y * HH + z * HD + 0.004, 0];
};
export function film(box) {
  box.innerHTML = '<div class="slab"><div class="face back"></div></div>';
  const slab = box.querySelector(".slab"),
    code = box.querySelector(".back");
  const front = document.createElement("canvas"),
    rear = document.createElement("canvas");
  front.width = W;
  front.height = H;
  rear.width = 640;
  rear.height = 360;
  const ctx = front.getContext("2d"),
    g = rear.getContext("2d");
  const chords = FIRST.map((c) => ({ ...c }));
  code.innerHTML = back(chords);
  const live = Object.fromEntries(
    [...code.querySelectorAll("[data-live]")].map((b) => [b.dataset.live, b]),
  );
  const rows = [...code.querySelectorAll(".chord")];
  rows.forEach((r, i) => r.querySelector("label").style.setProperty("--c", chords[i].color));
  let time = 0;
  const api = {
    chords,
    front,
    rear,
    // the code is part of the page, so it can be changed: lay it on the panel's back
    draw(q, at) {
      lay(box, slab, q, at);
    },
    // without the live room, the film itself is laid on the panel too
    flat() {
      const face = document.createElement("div");
      face.className = "face front";
      face.append(front);
      slab.append(face);
    },
    get bar() {
      return Math.floor(time / BAR);
    },
    // the light it gives off: the chord's own colour, stronger on the beat
    get light() {
      const v = parseInt(chords[Math.floor(time / BAR)].color.slice(1), 16),
        k = 0.5 + 0.75 * Math.exp(-(time % BEAT) * 7);
      return [v >> 16, (v >> 8) & 255, v & 255].map((n) => ((n / 255) ** 2.2 + 0.012) * k);
    },
    at(t) {
      time = ((t % LONG) + LONG) % LONG;
      picture(ctx, time, chords);
      const bar = Math.floor(time / BAR),
        beat = time % BEAT;
      drawn(g, chords, bar);
      rows.forEach((r, i) => r.classList.toggle("now", i === bar));
      code.style.setProperty("--now", chords[bar].color);
      live.t.textContent = time.toFixed(2);
      live.bar.textContent = bar;
      live.chord.textContent = '"' + chords[bar].name + '"';
      live.beat.textContent = beat.toFixed(2);
      live.kick.textContent = Math.exp(-beat * 9).toFixed(2);
    },
    get time() {
      return time;
    },
  };
  code.addEventListener("input", (e) => {
    const i = +e.target.dataset.i;
    if (e.target.type === "color") {
      chords[i].color = e.target.value.toUpperCase();
      e.target.parentNode.style.setProperty("--c", chords[i].color);
      e.target.nextElementSibling.textContent = chords[i].color;
    } else chords[i].name = e.target.value;
    api.at(time);
    api.changed?.(i);
  });
  code.addEventListener("focusin", (e) => {
    if (e.target.dataset.i) api.changed?.(+e.target.dataset.i);
  });
  return api;
}
