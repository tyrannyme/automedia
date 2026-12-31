import { open } from "node:fs/promises";
import { AppError } from "@shared/errors.ts";
import { loadWebp } from "./animation-encode.ts";
import { encodeFrameOffThread } from "./codecs.ts";
import type { RgbaImage } from "./png-decode.ts";

function webpHeader(width: number, height: number): Buffer {
  const header = Buffer.alloc(44);
  header.write("RIFF");
  header.write("WEBPVP8X", 8);
  header.writeUInt32LE(10, 16);
  header[20] = 0x12; // animation and alpha
  header.writeUIntLE(width - 1, 24, 3);
  header.writeUIntLE(height - 1, 27, 3);
  header.write("ANIM", 30);
  header.writeUInt32LE(6, 34); // transparent background, loop forever
  return header;
}

/** Await each write before requesting another screenshot, even on a slow disk. */
export async function writeAnimation(
  outputPath: string,
  format: "gif" | "webp",
  size: { width: number; height: number },
  quality: number | undefined,
  frames: AsyncIterable<{ png: Uint8Array; durationMs: number }>,
): Promise<void> {
  await using file = await open(outputPath, "w");
  let length = 0;
  if (format === "webp") {
    const header = webpHeader(size.width, size.height);
    await file.writeFile(header);
    length = header.length;
  }
  let first = true;
  for await (const frame of frames) {
    const bytes = await encodeFrameOffThread({ format, ...frame, quality, first });
    length += bytes.length;
    if (format === "webp" && length > 0xffff_fffe) {
      throw new AppError("export_too_large", "Encoded WebP exceeds the 4 GiB file limit");
    }
    await file.writeFile(bytes);
    first = false;
  }
  if (first) throw new AppError("encode_failed", "No animation frames captured");
  if (format === "gif") {
    await file.writeFile(new Uint8Array([0x3b]));
  } else {
    const sizeField = Buffer.alloc(4);
    sizeField.writeUInt32LE(length - 8);
    await file.write(sizeField, 0, 4, 4);
  }
}

/** Decodes the first frame of a still or animated WebP. */
export async function decodeWebp(bytes: Uint8Array): Promise<RgbaImage> {
  const webp = await loadWebp();
  // wasm-webp's decodeRGBA returns a view into freed wasm memory, so read
  // through the animation decoder even for single-frame files.
  const first = webp.decodeAnimation(bytes, true)?.[0];
  if (!first) {
    throw new AppError("probe_failed", "WebP could not be decoded");
  }
  return { width: first.width, height: first.height, data: first.data.slice() };
}
