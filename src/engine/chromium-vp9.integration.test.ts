import { existsSync } from "node:fs";
import { chromium } from "playwright";
import {
  AV_PIX_FMT_YUV420P,
  AV_PIX_FMT_YUVA420P,
  AVERROR_EAGAIN,
  AVERROR_EOF,
  Codec,
  CodecContext,
  FF_DECODER_VP9,
  FFmpegError,
  Frame,
  Packet,
} from "node-av";
import { describe, expect, it } from "vitest";
import { openChromiumVp9Encoder } from "./chromium-vp9.ts";

const width = 64;
const height = 48;
const luma = width * height;

function frameOf(y: number, alpha: number | undefined): Frame {
  const planes = [Buffer.alloc(luma, y), Buffer.alloc(luma / 4, 90), Buffer.alloc(luma / 4, 170)];
  if (alpha !== undefined) planes.push(Buffer.alloc(luma, alpha));
  return Frame.fromVideoBuffer(Buffer.concat(planes), {
    width,
    height,
    format: alpha === undefined ? AV_PIX_FMT_YUV420P : AV_PIX_FMT_YUVA420P,
  });
}

/** The first luma and chroma values of every picture in a VP9 stream. */
async function decode(stream: readonly Uint8Array[]): Promise<number[][]> {
  const codec = Codec.findDecoderByName(FF_DECODER_VP9);
  if (!codec) throw new Error("no VP9 decoder");
  const decoder = new CodecContext();
  decoder.allocContext3(codec);
  FFmpegError.throwIfError(await decoder.open2(codec, null));
  const packet = new Packet();
  packet.alloc();
  const frame = new Frame();
  frame.alloc();
  const shown: number[][] = [];
  const drain = async () => {
    for (;;) {
      const received = await decoder.receiveFrame(frame);
      if (received === AVERROR_EAGAIN || received === AVERROR_EOF) return;
      FFmpegError.throwIfError(received);
      const pixels = frame.toBuffer();
      shown.push([pixels[0] ?? 0, pixels[luma] ?? 0, pixels[luma + luma / 4] ?? 0]);
      frame.unref();
    }
  };
  for (const data of stream) {
    packet.data = Buffer.from(data);
    FFmpegError.throwIfError(await decoder.sendPacket(packet));
    packet.unref();
    await drain();
  }
  await decoder.sendPacket(null);
  await drain();
  packet.free();
  frame.free();
  decoder.freeContext();
  return shown;
}

function near(actual: number | undefined, expected: number): void {
  expect(Math.abs((actual ?? -99) - expected)).toBeLessThanOrEqual(3);
}

describe.skipIf(!existsSync(chromium.executablePath()))("VP9 from Chromium", () => {
  it.each([false, true])(
    "returns every frame in order (transparent: %s)",
    async (transparent) => {
      const encoder = await openChromiumVp9Encoder({
        codec: "vp09.00.41.08",
        quantizer: 20,
        width,
        height,
        fps: 5,
        transparent,
      });
      const levels = Array.from({ length: 12 }, (_, index) => 40 + index * 12);
      const packets = [];
      try {
        for (const level of levels) {
          packets.push(
            ...(await encoder.encode(frameOf(level, transparent ? 255 - level : undefined))),
          );
        }
        packets.push(...(await encoder.flush()));
      } finally {
        encoder.close();
      }
      expect(packets.map((packet) => packet.frame)).toEqual(levels.map((_, index) => index));
      expect(packets.flatMap((packet) => (packet.key ? [packet.frame] : []))).toEqual([0, 10]);
      const colors = await decode(packets.map((packet) => packet.data));
      expect(colors).toHaveLength(levels.length);
      levels.forEach((level, index) => {
        near(colors[index]?.[0], level);
        near(colors[index]?.[1], 90);
        near(colors[index]?.[2], 170);
      });
      const alphas = packets.flatMap((packet) => (packet.alpha ? [packet.alpha] : []));
      expect(alphas).toHaveLength(transparent ? levels.length : 0);
      if (!transparent) return;
      const decoded = await decode(alphas);
      levels.forEach((level, index) => near(decoded[index]?.[0], 255 - level));
    },
    30_000,
  );
});
