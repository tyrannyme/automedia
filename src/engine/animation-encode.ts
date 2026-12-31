import { Encoder as GifEncoder } from "modern-gif";
import createWebpModule, { type WebpModule } from "wasm-webp/dist/esm/webp-wasm.js";
import { CodecError } from "./codec-error.ts";
import { decodePngSync } from "./png-decode.ts";

let webpModule: Promise<WebpModule> | undefined;

export function loadWebp(): Promise<WebpModule> {
  webpModule ??= createWebpModule();
  return webpModule;
}

export type AnimationRequest = {
  format: "gif" | "webp";
  png: Uint8Array;
  durationMs: number;
  quality: number | undefined;
  first: boolean;
};

/** Keep the decoded pixels on the worker. Only compressed bytes cross the port. */
export async function encodeFrame(request: AnimationRequest): Promise<Uint8Array> {
  const { width, height, data } = decodePngSync(request.png);
  if (request.format === "webp") {
    const webp = await loadWebp();
    const still = webp.encode(data, width, height, true, {
      lossless: 1,
      quality: request.quality ?? 75,
    });
    if (
      !still ||
      Buffer.from(still.buffer, still.byteOffset, still.length).toString("ascii", 12, 16) !== "VP8L"
    ) {
      throw new CodecError("encode_failed", "Expected a lossless WebP frame");
    }
    // Strip the still's RIFF wrapper. ANMF stores a full canvas at (0, 0)
    // and replaces the previous pixels, including fully transparent ones.
    const frame = Buffer.alloc(24 + still.length - 12);
    frame.write("ANMF");
    frame.writeUInt32LE(frame.length - 8, 4);
    frame.writeUIntLE(width - 1, 14, 3);
    frame.writeUIntLE(height - 1, 17, 3);
    frame.writeUIntLE(request.durationMs, 20, 3);
    frame[23] = 2;
    frame.set(still.subarray(12), 24);
    return frame;
  }

  // Binary alpha, with the same 50% threshold as the original GIF export.
  for (let i = 3; i < data.length; i += 4) data[i] = data[i]! >= 128 ? 255 : 0;
  const gif = new GifEncoder({ width, height, looped: request.first });
  await gif.encode({
    data: new Uint8ClampedArray(data.buffer, data.byteOffset, data.length),
    delay: request.durationMs,
  });
  const bytes = new Uint8Array(await gif.flush());
  // Only the first frame supplies the screen descriptor, global palette and
  // loop extension. Each subsequent frame moves its palette after its image
  // descriptor as a local colour table. Each disposes to transparent.
  if (request.first) return bytes.subarray(0, -1);
  const palette = bytes.subarray(13, 13 + 256 * 3);
  const body = bytes.subarray(13 + palette.length, -1);
  const descriptorEnd = 8 + 10; // graphic control extension + image descriptor
  if (body[0] !== 0x21 || body[1] !== 0xf9 || body[8] !== 0x2c || body[17] !== 0) {
    throw new CodecError("encode_failed", "Unexpected GIF frame header");
  }
  body[17] = 0x87; // local table, 256 entries
  const frame = new Uint8Array(body.length + palette.length);
  frame.set(body.subarray(0, descriptorEnd));
  frame.set(palette, descriptorEnd);
  frame.set(body.subarray(descriptorEnd), descriptorEnd + palette.length);
  return frame;
}
