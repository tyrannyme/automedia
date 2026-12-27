#!/bin/sh
# Installs the Blood compiler that the automedia command is built with, through Blood's own installer. The installer checks the
# toolchain against the release's checksums; this checks the installer.
set -eu

version=0.0.25
installer_sha256=274a4dcb8b763c0f565110f77aa764f26b1d46dd071cbed569ecf195ede8adb3

dir="$(mktemp -d)"
curl -fsSL --retry 3 -o "$dir/install.sh" "https://github.com/anomalyco/blood/raw/v$version/tools/install/install.sh"
echo "$installer_sha256  $dir/install.sh" | shasum -a 256 -c -
sh "$dir/install.sh" --version "$version"
if [ -n "${GITHUB_PATH:-}" ]; then echo "$HOME/.blood/bin" >> "$GITHUB_PATH"; fi
