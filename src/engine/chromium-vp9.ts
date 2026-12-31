import type { Browser } from "playwright";
import * as v from "valibot";
import { AppError } from "@shared/errors.ts";
import type { Frame } from "node-av";
import { launchChromium } from "./chromium.ts";
import type { EncodedFrame, FrameEncoder } from "./video-encoder.ts";

/** A page needs a secure origin to have WebCodecs. The request never leaves the browser. */
const encoderPage = "https://encoder.invalid/";

/**
 * Two encoders, as libvpx does it: one for the picture, and one that codes
 * the alpha plane as the brightness of a gray video. `encode` answers with
 * the packets finished so far, each with its alpha once both are done.
 */
const pageScript = `(({ width, height, fps, quantizer, transparent, codec }) => {
  const ySize = width * height;
  const colorSize = ySize + 2 * Math.ceil(width / 2) * Math.ceil(height / 2);
  const gray = new Uint8Array(colorSize).fill(128);
  // Constant quality in libvpx codes keyframes finely and lets the frames
  // between them be coarser. One quantizer for all of them would make files
  // several times larger. This stays just above libvpx's picture quality.
  const between = Math.min(63, Math.round(quantizer * 1.2 + 20));
  const colorSpace = { primaries: "bt709", transfer: "bt709", matrix: "bt709", fullRange: false };
  let failure;
  const open = () => {
    const chunks = [];
    const encoder = new VideoEncoder({
      output(chunk) {
        const data = new Uint8Array(chunk.byteLength);
        chunk.copyTo(data);
        chunks.push({ data, key: chunk.type === "key" });
      },
      error(error) { failure ??= error; },
    });
    encoder.configure({
      codec, width, height, framerate: fps, bitrateMode: "quantizer",
      latencyMode: "realtime", hardwareAcceleration: "prefer-software",
    });
    return { encoder, chunks };
  };
  const streams = transparent ? [open(), open()] : [open()];
  let sent = 0;
  let taken = 0;
  const take = () => {
    if (failure) throw failure;
    const packets = [];
    while (streams.every(({ chunks }) => chunks.length > 0)) {
      const [color, alpha] = streams.map(({ chunks }) => chunks.shift());
      packets.push({
        data: color.data.toBase64(), key: color.key, frame: taken,
        ...(alpha && { alpha: alpha.data.toBase64() }),
      });
      taken += 1;
    }
    return packets;
  };
  window.vp9 = {
    async encode(base64) {
      const bytes = Uint8Array.fromBase64(base64);
      const keyFrame = sent % (fps * 2) === 0;
      streams.forEach(({ encoder }, index) => {
        let plane = bytes.subarray(0, colorSize);
        if (index === 1) {
          gray.set(bytes.subarray(colorSize, colorSize + ySize));
          plane = gray;
        }
        const frame = new VideoFrame(plane, {
          format: "I420", codedWidth: width, codedHeight: height,
          timestamp: Math.round((sent * 1e6) / fps), colorSpace,
        });
        encoder.encode(frame, { keyFrame, vp9: { quantizer: keyFrame ? quantizer : between } });
        frame.close();
      });
      sent += 1;
      // Two frames may wait, so capture and encoding overlap and memory stays flat.
      for (const { encoder } of streams) {
        while (encoder.encodeQueueSize > 2 && !failure) {
          await new Promise((resolve) => {
            encoder.addEventListener("dequeue", resolve, { once: true });
            setTimeout(resolve, 100);
          });
        }
      }
      return take();
    },
    async flush() {
      await Promise.all(streams.map(({ encoder }) => encoder.flush()));
      const packets = take();
      if (taken !== sent) throw new Error("the VP9 encoder dropped " + (sent - taken) + " frames");
      return packets;
    },
  };
})`;

const packetsSchema = v.array(
  v.object({
    data: v.string(),
    key: v.boolean(),
    frame: v.number(),
    alpha: v.optional(v.string()),
  }),
);

function encodedFrames(packets: v.InferOutput<typeof packetsSchema>): EncodedFrame[] {
  return packets.map(({ data, key, frame, alpha }) => {
    const encoded: EncodedFrame = { data: Buffer.from(data, "base64"), key, frame };
    if (alpha !== undefined) encoded.alpha = Buffer.from(alpha, "base64");
    return encoded;
  });
}

/**
 * VP9 from Chromium's own encoder, for Windows. The libvpx in node-av's
 * Windows builds is compiled for AVX-512 without checking the processor, so
 * on one without it the first frame ends the whole engine with an illegal
 * instruction. Chromium's libvpx checks.
 */
export async function openChromiumVp9Encoder(options: {
  codec: string;
  /** VP9's own scale, 0 to 63. */
  quantizer: number;
  width: number;
  height: number;
  fps: number;
  transparent: boolean;
}): Promise<FrameEncoder> {
  const browser: Browser = await launchChromium();
  try {
    const page = await browser.newPage();
    await page.route(encoderPage, (route) => route.fulfill({ contentType: "text/html", body: "" }));
    await page.goto(encoderPage);
    await page.evaluate(`${pageScript}(${JSON.stringify(options)})`);
    const run = async (call: string): Promise<EncodedFrame[]> => {
      try {
        return encodedFrames(v.parse(packetsSchema, await page.evaluate(call)));
      } catch (cause) {
        const reason = cause instanceof Error ? cause.message : String(cause);
        throw new AppError("encode_failed", `encode a VP9 frame: ${reason}`);
      }
    };
    return {
      codec: () => options.codec,
      async encode(frame: Frame) {
        let planes: string;
        try {
          planes = frame.toBuffer().toString("base64");
        } finally {
          frame.free();
        }
        return run(`window.vp9.encode("${planes}")`);
      },
      flush: () => run("window.vp9.flush()"),
      close() {
        void browser.close().catch(() => undefined);
      },
    };
  } catch (error) {
    await browser.close().catch(() => undefined);
    throw error;
  }
}
