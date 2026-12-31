import { copyFile, mkdtemp, rm } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { Encoder, FF_ENCODER_LIBX264, HardwareContext } from "node-av";
import { expect, it, vi } from "vitest";
import { prepareSeekProxies, readySeekProxy } from "./seek-proxies.ts";

it("uses a software encoder when the GPU pipeline fails", async () => {
  const root = await mkdtemp(path.join(os.tmpdir(), "automedia-proxy-"));
  const source = path.join(root, "clip.mp4");
  try {
    await copyFile("fixtures/fps-guns.mp4", source);
    vi.spyOn(HardwareContext, "create").mockImplementationOnce(() => {
      throw new Error("unsupported driver");
    });
    const encoder = vi.spyOn(Encoder, "create");
    await prepareSeekProxies(root, root);
    expect(encoder.mock.calls.map(([name]) => name)).toEqual([FF_ENCODER_LIBX264]);
    expect(await readySeekProxy(root, source)).toBeDefined();
  } finally {
    vi.restoreAllMocks();
    await rm(root, { recursive: true, force: true });
  }
});
