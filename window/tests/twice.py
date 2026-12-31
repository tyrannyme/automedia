"""A second start of the window: it hands over what it was given to the open one, and opens nothing itself.
python3 window/tests/twice.py"""
import json, os, shutil, subprocess, tempfile
from pathlib import Path

from job import PORT, ROOT, api, started

with tempfile.TemporaryDirectory(prefix="automedia-twice-") as there:
    folder = Path(there)
    library, engine = started(folder)
    try:
        shutil.copy(next(library.glob("compositions/**/*.wav")), folder / "bell.wav")
        both = folder / "both"
        both.write_text(f"""set -e
window/start --open poster & first=$!
sleep 2.5
timeout 5 window/start --open flash
for i in $(seq 60); do grep -q '"open":"flash"' {library}/window.json && break; sleep 0.1; done
cp {library}/window.json {folder}/one.json
timeout 5 window/start {folder}/bell.wav
sleep 2.5
kill $first
""")
        env = dict(os.environ, AUTOMEDIA_TEST_LIBRARY=str(library), AUTOMEDIA_TEST_PORT=str(PORT), KWIN_LOG=str(folder / "screen.log"))
        r = subprocess.run([ROOT / "window/tools/hidden", "bash", both], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=40)
        assert r.returncode == 0, r.stderr.decode()
        assert json.loads((folder / "one.json").read_text())["open"] == "flash", (folder / "one.json").read_text()
        assert "bell" in json.dumps(api("windowOpen", compositionId="flash")).lower(), "the file is in it"
    finally:
        engine.terminate()
        engine.wait(10)
print("a second start: ok")
