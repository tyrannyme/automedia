import {
  AVCOL_PRI_BT709,
  AVCOL_RANGE_JPEG,
  AVCOL_RANGE_MPEG,
  AVCOL_SPC_BT709,
  AVCOL_TRC_BT709,
  AVERROR_EAGAIN,
  AVERROR_EOF,
  AV_PICTURE_TYPE_NONE,
  AV_PKT_DATA_MATROSKA_BLOCKADDITIONAL,
  AV_PIX_FMT_YUV420P,
  AV_PIX_FMT_YUVA420P,
  AV_PIX_FMT_YUVJ420P,
  Codec,
  CodecContext,
  Dictionary,
  FF_DECODER_MJPEG,
  FF_DECODER_PNG,
  FF_ENCODER_H264_NVENC,
  FF_ENCODER_LIBVPX_VP9,
  FF_ENCODER_LIBX264,
  FFmpegError,
  FilterAPI,
  Frame,
  Packet,
  Rational,
  type FFEncoderCodec,
} from "node-av";
import { AppError } from "@shared/errors.ts";
import { openChromiumVp9Encoder } from "./chromium-vp9.ts";

export type EncodedFrame = {
  data: Uint8Array;
  alpha?: Uint8Array;
  key: boolean;
  /** Presentation frame number. */
  frame: number;
};

export type FrameEncoder = {
  /** The codec string for the container, known once the first packet is out. */
  codec(): string;
  /** Takes the next frame, and frees it, and returns whatever packets are ready. */
  encode(frame: Frame): Promise<EncodedFrame[]>;
  flush(): Promise<EncodedFrame[]>;
  close(): void;
};

type EncoderChoice = { name: FFEncoderCodec; options: Record<string, string> };

/**
 * H.264 levels from 4.1, which every HD player decodes: the largest frame and
 * the macroblocks a second each allows, and its High profile bitrate and
 * buffer limits.
 */
const h264Levels = [
  { level: "4.1", frame: 8_192, rate: 245_760, bitrate: 62_500_000, buffer: 78_125_000 },
  { level: "4.2", frame: 8_704, rate: 522_240, bitrate: 62_500_000, buffer: 78_125_000 },
  { level: "5.1", frame: 36_864, rate: 983_040, bitrate: 300_000_000, buffer: 300_000_000 },
  { level: "5.2", frame: 36_864, rate: 2_073_600, bitrate: 300_000_000, buffer: 300_000_000 },
];

/**
 * The lowest level that fits the picture, and its rate limits. Left to
 * themselves, encoders pick a level from the frame size alone: NVENC then
 * holds the stream under it, which caps a high quality, and x264 ignores it,
 * which writes a stream players may refuse.
 */
function h264Level(width: number, height: number, fps: number) {
  const frame = Math.ceil(width / 16) * Math.ceil(height / 16);
  const fit = h264Levels.find((level) => frame <= level.frame && frame * fps <= level.rate);
  if (!fit) return {};
  return { level: fit.level, maxrate: String(fit.bitrate), bufsize: String(fit.buffer) };
}

/** 40 at quality 1, 15 at 100, on VP9's 0-63 scale. */
function vp9Quantizer(quality: number): number {
  return Math.round(40 - (quality - 1) * (25 / 99));
}

const vp9Codec = "vp09.00.41.08";

/**
 * H.264 for MP4: NVENC on a machine that has it, x264 otherwise. VP9 for
 * WebM. Both hold a constant quality that follows the export's, so busy
 * footage gets the bits it needs and a still slide stays small.
 *
 * Options are avcodec option names, not ffmpeg command-line ones: open2
 * silently ignores a key it doesn't know, such as `b:v`.
 */
export function encoderChoices(
  format: "mp4" | "webm",
  quality: number,
  width: number,
  height: number,
  fps: number,
): EncoderChoice[] {
  if (format === "webm") {
    const crf = String(vp9Quantizer(quality));
    return [
      {
        name: FF_ENCODER_LIBVPX_VP9,
        options: { crf, deadline: "realtime", "cpu-used": "5", "row-mt": "1" },
      },
    ];
  }
  // On the examples, 20 at the default saved about 30% over 17.
  // Keep the full range for drafts (38) and maximum detail (12).
  const quantizer = String(
    Math.round(quality <= 80 ? 38 - (quality - 1) * (18 / 79) : 20 - (quality - 80) * (8 / 20)),
  );
  const level = h264Level(width, height, fps);
  return [
    {
      name: FF_ENCODER_H264_NVENC,
      // NVENC's default 2 Mb/s target would cap the constant quality.
      options: {
        b: "0",
        rc: "vbr",
        cq: quantizer,
        ...level,
        preset: "p5",
        profile: "high",
        bf: "2",
      },
    },
    {
      name: FF_ENCODER_LIBX264,
      options: { crf: quantizer, ...level, preset: "veryfast", profile: "high", bf: "2" },
    },
  ];
}

let missingEncoders = new Set<FFEncoderCodec>();

/** For tests: forget which encoders failed to open. */
export function resetEncoderChoices(): void {
  missingEncoders = new Set();
}

async function openEncoder(
  format: "mp4" | "webm",
  quality: number,
  width: number,
  height: number,
  fps: number,
  transparent: boolean,
): Promise<{ context: CodecContext }> {
  for (const choice of encoderChoices(format, quality, width, height, fps)) {
    if (missingEncoders.has(choice.name)) continue;
    const codec = Codec.findEncoderByName(choice.name);
    if (!codec) continue;
    const context = new CodecContext();
    context.allocContext3(codec);
    context.width = width;
    context.height = height;
    context.pixelFormat = transparent ? AV_PIX_FMT_YUVA420P : AV_PIX_FMT_YUV420P;
    context.timeBase = new Rational(1, fps);
    context.framerate = new Rational(fps, 1);
    context.gopSize = fps * 2;
    context.colorRange = AVCOL_RANGE_MPEG;
    context.colorPrimaries = AVCOL_PRI_BT709;
    context.colorTrc = AVCOL_TRC_BT709;
    context.colorSpace = AVCOL_SPC_BT709;
    // A machine without the hardware fails here, cleanly; take the next one.
    const opened = await context.open2(codec, Dictionary.fromObject(choice.options));
    if (opened >= 0) return { context };
    context.freeContext();
    if (!transparent) missingEncoders.add(choice.name);
  }
  throw new AppError("encode_failed", `no ${format === "mp4" ? "H.264" : "VP9"} encoder opened`);
}

const hex = (value: number | undefined) => (value ?? 0).toString(16).padStart(2, "0");

/** The `avc1.PPCCLL` string from the SPS in an Annex B keyframe. */
function avcCodecString(data: Uint8Array): string | undefined {
  for (let index = 0; index + 7 < data.length; index += 1) {
    const startCode = data[index] === 0 && data[index + 1] === 0 && data[index + 2] === 1;
    if (startCode && ((data[index + 3] ?? 0) & 0x1f) === 7) {
      return `avc1.${hex(data[index + 4])}${hex(data[index + 5])}${hex(data[index + 6])}`;
    }
  }
  return undefined;
}

/** Turns captured screenshots into the frames the encoder takes. */
export type FrameConverter = {
  convert(bytes: Uint8Array): Promise<Frame>;
  close(): void;
};

/**
 * Converts full-range JPEG (BT.601) or transparent PNG (RGBA) to BT.709
 * limited range. Each capture worker decodes ahead of the one encoder.
 */
export async function openFrameConverter(transparent = false): Promise<FrameConverter> {
  const name = transparent ? FF_DECODER_PNG : FF_DECODER_MJPEG;
  const decoderCodec = Codec.findDecoderByName(name);
  if (!decoderCodec) throw new AppError("encode_failed", `no ${name} decoder`);
  const decoder = new CodecContext();
  decoder.allocContext3(decoderCodec);
  decoder.threadCount = 1;
  FFmpegError.throwIfError(await decoder.open2(decoderCodec, null), `open the ${name} decoder`);
  // Only the matrix and range change: Chromium's pixels already have BT.709
  // primaries and transfer, and its JPEGs encode them with BT.601 weights.
  // Converting in YUV is many times cheaper than through RGB, and a farm runs
  // one converter per browser, so each keeps to one thread.
  const toVideo = FilterAPI.create(
    transparent
      ? "scale=out_color_matrix=bt709:out_range=tv,format=yuva420p"
      : "colorspace=ispace=bt470bg:irange=pc:iprimaries=bt709:itrc=bt709:space=bt709:range=tv:primaries=bt709:trc=bt709:format=yuv420p",
    { graph: { nbThreads: 1 } },
  );
  const packet = new Packet();
  packet.alloc();
  const decoded = new Frame();
  decoded.alloc();
  // The filter graph only needs some time base; the encoder sets the real one.
  const timeBase = new Rational(1, 1);
  return {
    async convert(bytes) {
      packet.data = Buffer.from(bytes.buffer, bytes.byteOffset, bytes.byteLength);
      // Every screenshot is complete. Otherwise the PNG decoder adds the
      // previous picture's channels to this one as if it were a delta frame.
      packet.isKeyframe = true;
      FFmpegError.throwIfError(await decoder.sendPacket(packet), `read a ${name} frame`);
      packet.unref();
      FFmpegError.throwIfError(await decoder.receiveFrame(decoded), `decode a ${name} frame`);
      // Same planes as yuvj420p, said the current way.
      if (decoded.format === AV_PIX_FMT_YUVJ420P) decoded.format = AV_PIX_FMT_YUV420P;
      decoded.colorRange = AVCOL_RANGE_JPEG;
      decoded.timeBase = timeBase;
      decoded.pts = 0n;
      const [converted] = await toVideo.processAll(decoded);
      decoded.unref();
      if (!converted) throw new AppError("encode_failed", "a frame did not convert");
      return converted;
    },
    close() {
      packet.free();
      decoded.free();
      toVideo.close();
      decoder.freeContext();
    },
  };
}

/** Encodes converted frames, in order, into H.264 or VP9 packets. */
export async function openFrameEncoder(
  format: "mp4" | "webm",
  quality: number,
  width: number,
  height: number,
  fps: number,
  transparent = false,
): Promise<FrameEncoder> {
  if (format === "webm" && process.platform === "win32") {
    return openChromiumVp9Encoder({
      codec: vp9Codec,
      quantizer: vp9Quantizer(quality),
      width,
      height,
      fps,
      transparent,
    });
  }
  const { context: encoder } = await openEncoder(format, quality, width, height, fps, transparent);
  const output = new Packet();
  output.alloc();
  // H.264 names its profile and level in the SPS of the first keyframe.
  let codec = format === "webm" ? vp9Codec : "";
  let next = 0;

  const drain = async (): Promise<EncodedFrame[]> => {
    const packets: EncodedFrame[] = [];
    for (;;) {
      const received = await encoder.receivePacket(output);
      if (received === AVERROR_EAGAIN || received === AVERROR_EOF) return packets;
      FFmpegError.throwIfError(received, "encode a frame");
      const data = new Uint8Array(output.data ?? new Uint8Array());
      if (codec === "") codec = avcCodecString(data) ?? "avc1.640028";
      const packet: EncodedFrame = { data, key: output.isKeyframe, frame: Number(output.pts) };
      if (transparent) {
        // libvpx prefixes the VP9 alpha frame with an eight-byte BlockAddID.
        // The WebM muxer writes that ID itself. Copy the payload before unref.
        const block = output.getSideData(AV_PKT_DATA_MATROSKA_BLOCKADDITIONAL);
        if (!block || block.length <= 8 || block.readBigUInt64BE() !== 1n) {
          throw new AppError("encode_failed", "VP9 frame is missing its alpha channel");
        }
        packet.alpha = new Uint8Array(block.subarray(8));
      }
      packets.push(packet);
      output.unref();
    }
  };

  return {
    codec: () => codec,
    async encode(frame) {
      // Every decoded JPEG is an I picture, and encoders take that as an
      // order: each frame would be coded alone, with nothing left over for
      // motion. The encoder places its own keyframes.
      frame.pictType = AV_PICTURE_TYPE_NONE;
      frame.pts = BigInt(next);
      next += 1;
      try {
        FFmpegError.throwIfError(await encoder.sendFrame(frame), "encode a frame");
      } finally {
        frame.free();
      }
      return drain();
    },
    async flush() {
      FFmpegError.throwIfError(await encoder.sendFrame(null), "finish encoding");
      return drain();
    },
    close() {
      output.free();
      encoder.freeContext();
    },
  };
}
