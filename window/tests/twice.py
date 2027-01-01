"""A second start of the window: it hands over what it was given to the open one, and opens nothing itself.
python3 window/tests/twice.py"""
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

from job import PORT, QUIET, ROOT, WINDOWS, api, started, until


def inside(folder, library):
    """On the hidden screen, where all of them have to be."""
    program = [ROOT / "out/native/automedia-window.exe", "--library", library, "--port", str(PORT), "--mute"] if WINDOWS else [ROOT / "window/start"]
    run = dict(cwd=ROOT, env=dict(os.environ, AUTOMEDIA_TEST_LIBRARY=str(library), AUTOMEDIA_TEST_PORT=str(PORT)), **QUIET)
    first = subprocess.Popen([*program, "--open", "poster"], **run)
    try:
        time.sleep(2.5)
        subprocess.run([*program, "--open", "flash"], timeout=5, check=True, **run)

        def there():
            return json.loads((library / "window.json").read_text())["open"] == "flash"
        until(there, 6)
        subprocess.run([*program, folder / "bell.wav"], timeout=5, check=True, **run)
        time.sleep(2.5)
        assert first.poll() is None, "the first one is gone"
    finally:
        first.kill()
        first.wait(5)


def main():
    with tempfile.TemporaryDirectory(prefix="automedia-twice-", ignore_cleanup_errors=WINDOWS) as there:
        folder = Path(there)
        library, engine = started(folder)
        try:
            shutil.copy(next(library.glob("compositions/**/*.wav")), folder / "bell.wav")
            if WINDOWS:
                inside(folder, library)
            else:
                env = dict(os.environ, KWIN_LOG=str(folder / "screen.log"))
                r = subprocess.run([ROOT / "kit/tools/hidden", sys.executable, __file__, "inside", folder, library, str(PORT)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=40)
                assert r.returncode == 0, r.stderr.decode()
            assert "bell" in json.dumps(api("windowOpen", compositionId="flash")).lower(), "the file is in it"
        finally:
            engine.terminate()
            engine.wait(10)
    print("a second start: ok")


if sys.argv[1:2] == ["inside"]:
    PORT = int(sys.argv[4])
    inside(Path(sys.argv[2]), Path(sys.argv[3]))
else:
    main()
