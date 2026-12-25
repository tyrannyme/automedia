#!/usr/bin/env node
// Built by `pnpm build:cli`. Releases commit the results to the `cli` branch,
// so installing github:tyrannyme/automedia#cli needs no build step.
const { spawnSync } = require("node:child_process");
const path = require("node:path");

// The command itself is a small native program, built from command/. Where it
// runs, it takes this process's place, so no Node stays behind for as long as
// the agent lives. Windows can't do that, and some systems have no build of
// it, so there the same command runs on Node, as it does on a Node without execve.
const native = path.join(__dirname, `../cli/automedia-${process.platform}-${process.arch}`);
const canReplace = process.platform !== "win32" && typeof process.execve === "function";
if (canReplace && spawnSync(native, ["--version"]).status === 0) {
  process.execve(native, [native, ...process.argv.slice(2)], {
    ...process.env,
    AUTOMEDIA_NODE: process.execPath,
  });
}
require("../cli/automedia.js");
