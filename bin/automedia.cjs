#!/usr/bin/env node
// Releases commit the built command to the `cli` branch, so installing
// github:tyrannyme/automedia#cli needs no build step.
const { spawnSync } = require("node:child_process");
const { existsSync } = require("node:fs");
const path = require("node:path");

// The command is a native program, built from command/. It takes this
// process's place, so no Node stays behind for as long as the agent lives.
// Windows can't do that.
const system = `${process.platform}-${process.arch}`;
const windows = process.platform === "win32";
const native = path.join(__dirname, `../cli/automedia-${system}${windows ? ".exe" : ""}`);
const args = process.argv.slice(2);
if (!existsSync(native)) {
  const older = { "darwin-x64": "Macs with an Intel processor", "linux-arm64": "Linux on ARM" }[
    system
  ];
  // The last one that ran on Node. The release workflow keeps this commit in the history of the `cli` branch.
  const last = "3c01f3357c041ffa98c8716808b4336278ed21c1";
  console.error(
    older
      ? `This version of Automedia doesn't run on ${older}. Version 0.8.0 is the last one that does. To install it:\n\n  npm install -g github:tyrannyme/automedia#${last}\n\nIf your agent's settings name github:tyrannyme/automedia#cli, write github:tyrannyme/automedia#${last} there instead.`
      : `Automedia doesn't run on ${system}. It runs on Linux and Windows with an x64 processor, and on Macs with Apple silicon.`,
  );
  process.exit(1);
}
if (!windows) process.execve(native, [native, ...args], process.env);
const { status, error } = spawnSync(native, args, { stdio: "inherit", windowsHide: true });
if (error) console.error(error.message);
process.exit(status ?? 1);
