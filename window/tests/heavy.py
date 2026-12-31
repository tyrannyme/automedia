"""A picture that takes very long holds nobody up: python3 window/tests/heavy.py [PICTURES]
An image and a film that never finish drawing. What is there stays, a word says so, the wall and the others open at once,
and the browser of what was left ends."""
import os, struct, sys, tempfile, time, zlib
from pathlib import Path

import job


def png(path, w, h):
    """Red, with a bright bar, so that one sees which picture stands there."""
    row = b"\0" + b"\xb0\x20\x30" * (w // 3) + b"\xff\xe0\x40" * (w - w // 3)
    part = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(row * h)) + part(b"IEND", b""))


def browsers(id):
    """The hidden browsers of the window that plays this script."""
    l = []
    for p in Path("/proc").iterdir():
        try:
            line = (p / "cmdline").read_bytes() if p.name.isdigit() else b""
            if b"--remote-debugging-pipe" in line and b"--type=" not in line:
                up = p
                while up.name not in ("0", "1"):
                    up = Path("/proc") / next(x for x in (up / "status").read_text().splitlines() if x.startswith("PPid")).split()[1]
                    if str(id).encode() in (up / "cmdline").read_bytes():
                        l.append(int(p.name)); break
        except (OSError, StopIteration):
            continue
    return l


with tempfile.TemporaryDirectory(prefix="automedia-heavy-", dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as there:
    folder = Path(there)
    library, engine = job.started(folder)
    try:
        for name, kind in (("Endless image", "image"), ("Endless film", "film")):
            id = job.api("duplicateComposition", compositionId="loop")["id"]
            job.api("updateSettings", compositionId=id, name=name, kind=kind)
            home = library / "compositions" / id
            (home / ".automedia").mkdir(exist_ok=True)
            # it was drawn once, before it became this slow
            for file, w, h in (("thumbnail", 320, 180), ("cover", 1000, 562)):
                png(home / ".automedia" / f"{file}.png", w, h)
            script = next(home.glob("blocks/*/script.js"))
            script.write_text("window.automedia.registerRenderer(() => new Promise(() => {}))\n")
            shots = Path(sys.argv[1]) if sys.argv[1:] else folder
            shots.mkdir(exist_ok=True)
            began = time.time()
            w = job.window(folder, library, kind, ["wait 3500", "see Still drawing it", "key Ctrl Enter", "see The new picture isn’t there yet", f"shot {shots}/{kind}-waits.png",
                "key Backspace", "wait 600", "see Harbour poster", "tap Harbour poster", "wait 300", "wait 1500", "gone Still drawing it", "see Say what to change", f"shot {shots}/{kind}-other.png", "wait 2500"], opened=id)
            seen = 0
            while w.poll() is None and time.time() < began + 40:
                seen = max(seen, len(browsers(folder / (kind + ".txt"))))
                time.sleep(.3)
            job_log = [l for l in (folder / "screen.log").read_text().splitlines() if l.startswith(("Step", "waited", "picture"))]
            assert w.wait(5) == 0, job_log
            assert not job_log, job_log
            assert not browsers(folder / (kind + ".txt")), "a hidden browser is left"
            print(f"{kind}: ok, {time.time()-began:.0f} s, at most {seen} browsers at once")
    finally:
        engine.terminate()
        engine.wait(10)
