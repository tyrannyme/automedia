#!/bin/bash
# The AppImage as a person gets it: it starts its command, which lists the tools, makes a composition and a picture of it.
set -euo pipefail
image=$(realpath "$1"/Automedia-*.AppImage); chmod +x "$image"
room=$(mktemp -d); trap '"$image" stop --library "$room/library" --port 47999 || true; rm -rf "$room"' EXIT
export APPIMAGE_EXTRACT_AND_RUN=1
# An AppImage that starts puts itself into the menu of whoever starts it. This one gets a home of its own, so that it can't take
# the place of an installed Automedia. What was downloaded once stays in the cache.
export XDG_CACHE_HOME=${XDG_CACHE_HOME:-$HOME/.cache} HOME=$room/home XDG_DATA_HOME=$room/home/data XDG_CONFIG_HOME=$room/home/config
mkdir -p "$HOME"
"$image" --version
python3 "$(dirname "$0")/try.py" "$image" "$room"
