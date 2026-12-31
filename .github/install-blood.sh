#!/bin/sh
# Installs the Blood compiler that the automedia command is built with, through Blood's own installer. The installer checks the
# toolchain against the release's checksums; this checks the installer.
set -eu

version=0.0.28
installer_sha256=29e42b571c5a519500dd65a94a285d20ade25f9a953f78c935f139309b526251

dir="$(mktemp -d)"
curl -fsSL --retry 3 -o "$dir/install.sh" "https://github.com/anomalyco/blood/raw/v$version/tools/install/install.sh"
echo "$installer_sha256  $dir/install.sh" | shasum -a 256 -c -
sh "$dir/install.sh" --version "$version"
if [ -n "${GITHUB_PATH:-}" ]; then echo "$HOME/.blood/bin" >> "$GITHUB_PATH"; fi
