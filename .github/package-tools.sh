#!/bin/sh
# What window/package needs beside Fedora's own packages: the start of an AppImage, and NSIS for the Windows setup.
set -eu

to="${1:?a folder}"
mkdir -p "$to/appimage" "$to/nsis"
fetch() {
  curl -fsSL --retry 3 -o "$to/$2" "https://github.com/electron-userland/electron-builder-binaries/releases/download/$1"
  echo "$3  $to/$2" | sha256sum -c -
}
fetch appimage%401.0.3/appimage-tools-runtime-20251108.tar.gz appimage.tar.gz 84021a78ee214ae6fd33a2d62a92ba25542dd10bc86bf117a9b2d0bba44e7665
fetch nsis-3.0.4.1/nsis-3.0.4.1.7z nsis.7z 9877df902530f96357d13a7a31ae2b9df67f48b11ffc9a1700a7c961574ec5fa
tar xzf "$to/appimage.tar.gz" -C "$to/appimage"
7z x -y -o"$to/nsis" "$to/nsis.7z" > "$to/nsis.log"
chmod +x "$to/nsis/linux/makensis" "$to/appimage/linux/x64/mksquashfs"
