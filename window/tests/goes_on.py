"""An export goes on where it stopped, and the window says so: python3 window/tests/goes_on.py [PICTURES]
The engine is lost in the middle of a film, once with the window closed and once with it open."""
import json, os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path

import job


def drawn(id):
    return job.api("getExport", jobId=id).get("frame", 0)


def goes_on(folder, pictures):
    library, engine = job.started(folder)
    shot = lambda n: f"shot {pictures / n}.png"

    def mine():
        """The engine that answers now."""
        try:
            h = json.load(urllib.request.urlopen(f"http://127.0.0.1:{job.PORT}/health", timeout=1))
        except OSError:
            return []
        assert h["library"] == str(library), h
        return [h["pid"]]
    about = library / "compositions/paper-boat/composition.json"
    engine.kill(); engine.wait()
    about.write_text(json.dumps(dict(json.loads(about.read_text()), width=960, height=540, fps=45, durationSeconds=20)))
    engine = subprocess.Popen([job.ROOT / "out/native/automedia", "daemon", "--library", library, "--port", str(job.PORT)], stderr=subprocess.DEVNULL)
    try:
        def up():
            try:
                return job.api("listCompositions")
            except OSError:
                return False
        job.until(up)
        id = job.api("startExport", compositionId="paper-boat", format="mp4")["id"]
        def begun():
            return drawn(id) > 150
        job.until(begun, 40)
        engine.kill(); engine.wait()                         # the window finds no engine, and starts one
        t0 = time.time()
        w = job.window(folder, library, "goes_on", ["key Ctrl E", shot("1-goes-on"), "wait 5000", shot("2-lost"), "wait 2000", shot("3-again"), "wait 9000", shot("4-done")], opened="paper-boat")
        def resumed():
            try:
                return job.api("getExport", jobId=id).get("resumedFrom")
            except OSError:
                return False
        first = job.until(resumed, 30)
        assert first > 150
        def further():
            return drawn(id) > first + 150
        job.until(further, 40)
        for p in mine():
            os.kill(p, 9)
        def on():
            r = resumed()
            return r and r > first and r
        second = job.until(on, 30)
        def done():
            return job.api("getExport", jobId=id)["phase"] == "completed"
        job.until(done, 60)
        assert w.wait(40) == 0, (folder / "goes_on.log").read_text()
        assert len(list((library / "compositions/paper-boat/exports").glob("*.mp4"))) == 1
        print((folder / "goes_on.log").read_text()); [print(p.name, round(p.stat().st_mtime - t0, 1)) for p in sorted(pictures.glob("*.png"))]
        print(f"went on from {first}, then from {second}")
    finally:
        engine.kill()
        for p in mine():
            os.kill(p, 15)


with tempfile.TemporaryDirectory(dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as folder:
    pictures = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(folder)
    pictures.mkdir(parents=True, exist_ok=True)
    goes_on(Path(folder), pictures)
