import { getAudioContext, hush, initAudio, initStrudel } from "@strudel/web";
import authored from "./pattern.js";

await initStrudel();

let playing = false;
let playRequested = false;
let lastGain = 1;
let generation = 0;
let startPromise = null;

function selfTrack() {
  const element = document.getElementById("automedia-documents");
  if (!element) return null;
  try {
    const parsed = JSON.parse(element.textContent || "{}");
    const tracks = Array.isArray(parsed.tracks) ? parsed.tracks : [];
    return (
      tracks.find(
        (track) => track.kind === "music" && location.pathname.includes("/music/" + track.asset + "/"),
      ) ?? null
    );
  } catch {
    return null;
  }
}

function patternGain() {
  const track = selfTrack();
  if (!track || track.mute) return 0;
  return Math.max(0, Math.min(1, Number(track.volume ?? 1)));
}

function voice(gain) {
  return typeof authored === "function" ? authored(gain) : authored;
}

async function start() {
  playRequested = true;
  const gain = patternGain();
  if (gain === 0) {
    stop();
    return;
  }
  if (playing && gain === lastGain) return;
  if (startPromise) return startPromise;

  const requestGeneration = generation;
  startPromise = (async () => {
    await initAudio();
    await getAudioContext().resume();
    if (!playRequested || generation !== requestGeneration) return;
    hush();
    voice(gain).play();
    lastGain = gain;
    playing = true;
  })();

  try {
    await startPromise;
  } finally {
    startPromise = null;
    if (playRequested && !playing && generation !== requestGeneration) void start();
  }
}

function stop() {
  playRequested = false;
  generation += 1;
  hush();
  playing = false;
}

window.addEventListener("message", (event) => {
  const message = event.data;
  if (!message || message.source !== "automedia") return;
  if (message.type === "play") void start();
  if (message.type === "pause") stop();
  if (message.type === "gain") {
    if (message.mute || message.volume === 0) stop();
    else if (playing) void start();
  }
});
