// Run from the checkout after building the pinned codecs and CLI manifest.
import { execFileSync } from "node:child_process";
import { access, chmod, copyFile, cp, mkdir, mkdtemp, rename, rm } from "node:fs/promises";
import path from "node:path";

const windows = process.platform === "win32";
const suffix = windows ? ".exe" : "";
const dist = path.resolve("out/native");
const codecs = path.resolve("out/codecs", windows ? "windows" : "linux");
const executable = "ffmpeg" + suffix;
await access(path.join(codecs, "codec-source.tar.gz"));
await mkdir(dist, { recursive: true });
execFileSync(process.execPath, ["command/stage-runtime.mjs", dist], { stdio: "inherit" });
// Never truncate a mapped executable, even if the previous build is busy.
const temporary = await mkdtemp(path.join(dist, ".publish-"));
const program = "automedia" + suffix;
try {
  execFileSync(
    "blood",
    ["build", "automedia.programs.native.main", "-o", path.join(temporary, program)],
    {
      cwd: "command",
      stdio: "inherit",
    },
  );
  await copyFile(path.join(codecs, executable), path.join(temporary, executable));
  await cp(path.join(codecs, "notices"), path.join(dist, "notices"), { recursive: true });
  for (const name of [executable, program]) {
    const file = path.join(temporary, name);
    if (!windows) await chmod(file, 0o755);
    await rename(file, path.join(dist, name));
  }
} finally {
  await rm(temporary, { recursive: true, force: true });
}
