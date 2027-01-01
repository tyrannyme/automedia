#!/bin/bash
# The app as a person gets it, from the disk image.
set -euo pipefail
room=$(mktemp -d); trap 'hdiutil detach -quiet "$room/disk" || true; rm -rf "$room"' EXIT
mkdir "$room/disk"
hdiutil attach -quiet -nobrowse -readonly -mountpoint "$room/disk" "$1"/Automedia-*.dmg
cp -R "$room/disk/Automedia.app" "$room/"
codesign --verify --strict --deep "$room/Automedia.app"
program="$room/Automedia.app/Contents/MacOS/automedia"
"$program" --version
python3 "$(dirname "$0")/try.py" "$program" "$room"
"$program" stop --library "$room/library" --port 47999
