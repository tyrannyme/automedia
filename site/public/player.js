import { calm } from "./hold.js";

// The film's clock, its sound and its three controls
export function player(el, f, signal) {
  let h;
  const run = el.querySelector(".run"),
    sound = el.querySelector(".sound"),
    bar = el.querySelector(".play input");
  let playing = !calm.matches,
    from = 0,
    since = performance.now(),
    ctx,
    buffer,
    source,
    seen = true;
  const now = () =>
    !playing
      ? from
      : source
        ? (from + ctx.currentTime - since) % 8
        : (from + (performance.now() - since) / 1000) % 8;
  const start = () => {
    since = source ? ctx.currentTime : performance.now();
  };
  const go = (to) => {
    from = to;
    if (sound.ariaPressed === "true" && playing) {
      source?.stop();
      source = ctx.createBufferSource();
      source.buffer = buffer;
      source.loop = true;
      source.loopEnd = 8;
      source.connect(ctx.destination);
      source.start(0, from);
    } else {
      source?.stop();
      source = null;
    }
    start();
    h.wake();
  };
  const say = () => {
    run.innerHTML = `<svg width="18" height="20" viewBox="0 0 18 20" fill="currentColor" aria-hidden="true"><path d="${playing ? "M1 1h5v18H1zM12 1h5v18h-5z" : "M1 0 18 10 1 20z"}"/></svg>`;
    run.ariaLabel = playing ? "Pause" : "Play";
    const on = sound.ariaPressed === "true";
    sound.innerHTML = `<svg width="22" height="20" viewBox="0 0 22 20" aria-hidden="true"><path fill="currentColor" d="M0 6h4l6-6v20l-6-6H0z"/><path fill="none" stroke="currentColor" stroke-width="2" d="${on ? "M13.5 6v8M17 3v14M20.5 0v20" : "m14 7 6 6m0-6-6 6"}"/></svg>${on ? "Sound on" : "Sound off"}`;
  };
  f.changed = (i) => {
    if (!playing || Math.floor(now() / 2) !== i) {
      go(i * 2 + 0.25);
    }
    h.wake();
  };
  run.onclick = () => {
    from = now();
    playing = !playing;
    go(from);
    say();
  };
  sound.onclick = async () => {
    if (!ctx) {
      ctx = new AudioContext();
      try {
        buffer = await ctx.decodeAudioData(
          await (await fetch("/art/v1/four-chords.m4a")).arrayBuffer(),
        );
      } catch {
        ctx = null;
        sound.textContent = "No sound";
        return;
      }
    }
    ctx.resume();
    const at = now();
    sound.ariaPressed = String(sound.ariaPressed !== "true");
    if (sound.ariaPressed === "true") playing = true;
    go(at);
    say();
  };
  bar.oninput = () => {
    go(bar.value / 30);
  };
  signal.addEventListener("abort", () => {
    source?.stop();
    ctx?.close();
  });
  const see = new IntersectionObserver(([e]) => {
    seen = e.isIntersecting;
    if (seen) h?.wake();
  });
  see.observe(el);
  signal.addEventListener("abort", () => see.disconnect());
  if (calm.matches) from = 4.25;
  sound.ariaPressed = "false";
  say();
  return {
    get playing() {
      return playing;
    },
    get seen() {
      return seen;
    },
    show() {
      const t = now();
      f.at(t);
      if (document.activeElement !== bar || playing) bar.value = t * 30;
    },
    start(held) {
      h = held;
      h.wake();
    },
  };
}
