import { effect, frame, init, target } from "vgpu";

const canvas = document.querySelector("canvas");
const context = canvas.getContext("2d");
const width = Number(document.documentElement.dataset.automediaWidth);
const height = Number(document.documentElement.dataset.automediaHeight);
canvas.width = width;
canvas.height = height;
const response = await fetch("./shader.wgsl");
if (!response.ok) throw new Error("shader.wgsl could not be loaded");
const source = await response.text();
const gpu = await init({ powerPreference: "high-performance" });
gpu.onError((error) => {
  window.setTimeout(() => {
    throw error;
  });
});

const output = target(gpu, { size: [width, height], format: "rgba8unorm" });
const plasma = effect(gpu, source, {
  set: { params: { time: 0, width, height, intensity: 1 } },
});

window.automedia.registerRenderer(async ({ timeSeconds, width, height, controls }) => {
  plasma.set({
    params: {
      time: timeSeconds,
      width,
      height,
      intensity: Number(controls.intensity ?? 1),
    },
  });
  frame(gpu, (currentFrame) => currentFrame.pass(output, plasma));
  const pixels = await output.read();
  const clamped = new Uint8ClampedArray(pixels.buffer, pixels.byteOffset, pixels.byteLength);
  context.putImageData(new ImageData(clamped, width, height), 0, 0);
});

window.addEventListener("beforeunload", () => gpu.dispose(), { once: true });
