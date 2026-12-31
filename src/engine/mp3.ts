import { open } from "node:fs/promises";
import { AppError } from "@shared/errors.ts";

/**
 * Mediabunny writes the correct start delay but assumes the last MP3 frame
 * is full. Finish its LAME tag using the actual length of the rendered mix.
 * Our 48 kHz MPEG-1 Layer III output has 1152 samples per frame.
 */
export async function finishMp3(filePath: string, samples: number): Promise<void> {
  await using file = await open(filePath, "r+");
  const header = Buffer.alloc(188);
  await file.read(header, 0, header.length, 0);
  // No ID3 or MPEG CRC. Four header bytes, then mono or stereo side info.
  const xing = header.readUInt8(3) >> 6 === 3 ? 21 : 36;
  const lame = xing + 116; // identifier, flags, frame count, byte count, TOC
  if (
    !["Xing", "Info"].includes(header.toString("ascii", xing, xing + 4)) ||
    header.readUInt32BE(xing + 4) !== 7 ||
    header.toString("ascii", lame, lame + 4) !== "LAME"
  ) {
    throw new AppError("encode_failed", "MP3 is missing its gapless playback tag");
  }
  const frames = header.readUInt32BE(xing + 8);
  const delay = header.readUInt16BE(lame + 21) >> 4;
  const padding = frames * 1152 - samples - delay;
  if (padding < 0 || padding > 0xfff) {
    throw new AppError("encode_failed", "MP3 padding does not fit its playback tag");
  }
  header.writeUIntBE((delay << 12) | padding, lame + 21, 3);
  // LAME's tag CRC covers the MPEG header through the music CRC.
  let crc = 0;
  for (const byte of header.subarray(0, lame + 34)) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit += 1) crc = (crc >>> 1) ^ (crc & 1 ? 0xa001 : 0);
  }
  header.writeUInt16BE(crc, lame + 34);
  await file.write(header, lame + 21, 15, lame + 21);
}
