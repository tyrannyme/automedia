#!/bin/bash
# cli-branch.sh VERSION PARTS: the npm package with the command of every system, in this checkout. PARTS has what the apps
# workflow made. The programs keep the names of earlier releases, since an agent's settings may name one.
set -euo pipefail
version=$1; parts=$(realpath "$2"); cd "$(dirname "$0")/.."
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir -p "$work/linux" "$work/mac"
tar xzf "$parts/part-linux/linux.tar.gz" -C "$work/linux"
tar xzf "$parts/part-mac/mac.tar.gz" -C "$work/mac"
rm -rf cli; mkdir cli
cp -R "$parts/part-pages/runtime" "$parts/part-pages/automedia.json" cli/
cp -R "$work/linux/native/notices" cli/notices
add() {   # SYSTEM PROGRAM FFMPEG SUFFIX
  mkdir "cli/$1"
  install -m755 "$2" "cli/automedia-$1$4"
  install -m755 "$3" "cli/$1/ffmpeg$4"
}
add linux-x64 "$work/linux/native/automedia" "$work/linux/native/ffmpeg" ""
add darwin-arm64 "$work/mac/native/automedia" "$work/mac/native/ffmpeg" ""
add win32-x64 "$parts/part-windows/automedia.exe" "$parts/part-windows/ffmpeg.exe" .exe
node - "$version" <<'JS'
const { readFileSync, writeFileSync } = require("node:fs");
const all = JSON.parse(readFileSync("package.json", "utf8"));
// It needs nothing beside itself.
const { name, description, license, author, bin } = all;
const own = { name, version: process.argv[2], private: true, description, license, author, bin, files: ["bin", "cli"], os: ["linux", "darwin", "win32"], engines: { node: ">=22.18" } };
writeFileSync("package.json", `${JSON.stringify(own, null, 2)}\n`);
JS
# A version in the command that isn't the release's would make agents start a second engine.
test "$(cli/automedia-linux-x64 --version)" = "$version"
