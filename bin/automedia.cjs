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
  console.error(
    `Automedia has no command for ${system}. It runs on Linux and Windows with an x64 processor, and on Macs with Apple silicon.`,
  );
  process.exit(1);
}
if (!windows) process.execve(native, [native, ...args], process.env);
const { status, error } = spawnSync(native, args, { stdio: "inherit", windowsHide: true });
if (error) console.error(error.message);
process.exit(status ?? 1);
