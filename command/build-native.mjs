// Run from the checkout after building the pinned codecs and CLI manifest.
import { execFileSync } from "node:child_process";
import { cp, mkdir, copyFile, access } from "node:fs/promises";
import path from "node:path";

const windows = process.platform === "win32";
const suffix = windows ? ".exe" : "";
const dist = path.resolve("out/native");
const codecs = path.resolve("out/codecs", windows ? "windows" : "linux");
const executable = "ffmpeg" + suffix;
await access(path.join(codecs, "codec-source.tar.gz"));
await mkdir(dist, { recursive: true });
execFileSync(process.execPath, ["command/stage-runtime.mjs", dist], { stdio: "inherit" });
execFileSync(
  "blood",
  ["build", "automedia.native.main", "-o", path.join(dist, "automedia" + suffix)],
  { cwd: "command", stdio: "inherit" },
);
await copyFile(path.join(codecs, executable), path.join(dist, executable));
await cp(path.join(codecs, "notices"), path.join(dist, "notices"), { recursive: true });
