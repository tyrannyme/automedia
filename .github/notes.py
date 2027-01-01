#!/usr/bin/env python3
"""The notes of one version, from CHANGELOG.md: notes.py VERSION [--first]. --first gives the lines before the first
heading or list, as the updater shows them in the app."""
import re
import sys
from pathlib import Path

version = sys.argv[1]
text = (Path(__file__).resolve().parent.parent / "CHANGELOG.md").read_text(encoding="utf-8")
found = re.search(rf"^## {re.escape(version)}\b[^\n]*\n(.*?)(?=^## |\Z)", text, re.S | re.M)
if not found:
    sys.exit(f"CHANGELOG.md has no section for {version}")
body = found[1].strip()
print(re.split(r"^(?:#|- )", body, maxsplit=1, flags=re.M)[0].strip() if "--first" in sys.argv else body)
