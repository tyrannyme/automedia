// Feed the same captured JPEGs through the current software and default
// encoders. Write Annex B streams so neither muxer affects pixel comparisons.
import { build } from "vite";
import { createRequire } from "node:module";
import { readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const [dest, width, height, ...files] = process.argv.slice(2);
const require = createRequire(import.meta.url);
await build({
  configFile: false,
  logLevel: "error",
  resolve: { alias: { "@shared": path.resolve("src/shared") } },
  build: {
    outDir: "out/comparison",
    emptyOutDir: false,
    lib: { entry: "src/engine/video-encoder.ts", fileName: () => "encode.cjs", formats: ["cjs"] },
    rollupOptions: { external: [/^node:/, "playwright", "node-av"] },
  },
});
const { openFrameEncoder, openFrameConverter } = require(path.resolve("out/comparison/encode.cjs"));
const { Codec, CodecContext } = require("node-av");
const lookup = Codec.findEncoderByName.bind(Codec);
const open = CodecContext.prototype.open2;
let actual;
CodecContext.prototype.open2 = async function (codec, ...rest) {
  const result = await open.call(this, codec, ...rest);
  if (result >= 0) actual = codec.name;
  return result;
};
for (const mode of ["default", "software"]) {
  Codec.findEncoderByName = (name) =>
    mode === "software" && name === "h264_nvenc" ? null : lookup(name);
  const converter = await openFrameConverter();
  const encoder = await openFrameEncoder(
    "mp4",
    Number(process.env.COMPARE_QUALITY ?? 80),
    +width,
    +height,
    30,
  );
  console.log(mode, actual);
  const bytes = [];
  try {
    for (const file of files) {
      const frame = await converter.convert(await readFile(file));
      bytes.push(...(await encoder.encode(frame)));
    }
    bytes.push(...(await encoder.flush()));
    await writeFile(
      path.join(dest, mode + ".h264"),
      Buffer.concat(bytes.map((packet) => packet.data)),
    );
  } finally {
    converter.close();
    encoder.close();
  }
}
