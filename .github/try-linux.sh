#!/bin/bash
# The AppImage as a person gets it: it starts its command, which lists the tools, makes a composition and a picture of it.
set -euo pipefail
image=$(realpath "$1"/Automedia-*.AppImage); chmod +x "$image"
room=$(mktemp -d); trap '"$image" stop --library "$room/library" --port 47999 || true; rm -rf "$room"' EXIT
export APPIMAGE_EXTRACT_AND_RUN=1
"$image" --version
python3 "$(dirname "$0")/try.py" "$image" "$room"
