"""A render goes on where it stopped, whatever stopped it: python3 command/tests/resume.py [CASE...]
The cases run at the same time, each with an engine and a library of its own. The engine is killed at ten places, then its worker, then a kept frame is damaged and the film is changed. The file is the
same as one that was made in one go, and it is never there before it is whole."""
import array, json, os, signal, socket, subprocess, sys, tempfile, time
from pathlib import Path
from gallery import api

ROOT = Path(__file__).resolve().parents[2]
ENGINE = Path(os.environ.get("AUTOMEDIA_TEST_ENGINE", ROOT / "out/native/automedia")).resolve()
# Up to the storm, whose light comes out a little different each time the browser draws it.
SECONDS, FPS, FRAMES = 20, 45, 900


class Engine:
    def __init__(self, library):
        self.library = library
        with socket.create_server(("127.0.0.1", 0)) as s:
            self.port = s.getsockname()[1]
        self.start()

    def start(self):
        self.program = subprocess.Popen([ENGINE, "daemon", "--port", str(self.port), "--library", self.library], stderr=subprocess.DEVNULL)
        end = time.time() + 10
        while True:
            try:
                return self("listCompositions")
            except (OSError, ConnectionError):
                assert time.time() < end and self.program.poll() is None, "the engine doesn't start"
                time.sleep(.01)

    def kill(self):
        self.program.kill()
        self.program.wait()

    def __call__(self, op, **input):
        return api(self.port, op, **input)

    def until(self, id, what, seconds=100):
        end = time.time() + seconds
        while time.time() < end:
            j = self("getExport", jobId=id)
            assert j["phase"] != "failed", j
            if what(j):
                return j
            time.sleep(.01)
        raise AssertionError(("waited in vain", j))

    def export(self, **more):
        return self("startExport", compositionId="paper-boat", format="mp4", **more)["id"]


def frames(path):
    """The pictures, each with its digest."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-map", "0:v", "-f", "framemd5", "-"], check=True, capture_output=True, text=True).stdout
    return [l.split(",")[-1].strip() for l in r.splitlines() if not l.startswith("#")]


def same(a, b):
    """The same pictures to the last point. The browser's synths differ in the last bits from one time
    to the next, and AAC makes 0.0015 of that on average, where the music itself has 0.3."""
    assert frames(a) == frames(b), "other pictures than in one go"
    x, y = (array.array("f", subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-map", "0:a", "-f", "f32le", "-"], check=True, capture_output=True).stdout) for p in (a, b))
    apart = (sum((p - q) ** 2 for p, q in zip(x, y)) / len(x)) ** .5
    assert len(x) == len(y) and apart < .003, ("another sound than in one go", apart)


def worker_of(id):
    for p in Path("/proc").iterdir():
        try:
            line = (p / "cmdline").read_bytes()
        except OSError:
            continue
        if b"--render-worker" in line and id.encode() in line:
            return int(p.name)


class Case:
    def __init__(self, folder):
        library = folder / "library"
        subprocess.run([sys.executable, ROOT / "window/tests/library.py", library], check=True, stdout=subprocess.DEVNULL)
        self.folder, self.film, self.work = folder, library / "compositions/paper-boat", library / "cache/work"
        doc = json.loads((self.film / "composition.json").read_text())
        (self.film / "composition.json").write_text(json.dumps(dict(doc, width=960, height=540, fps=FPS, durationSeconds=SECONDS)))
        self.e = Engine(library)

    def files(self):
        return [f.name for f in (self.film / "exports").glob("*.mp4")]

    def left(self):
        return list(self.work.iterdir()) if self.work.exists() else []


def whole(j):
    return j["phase"] == "completed"


def after(frame):
    return lambda j: j.get("frame", 0) >= frame


def in_one_go(c):
    path = c.folder / "whole.mp4"
    c.e.until(c.e.export(path=str(path)), whole)
    os.remove(c.film / "exports" / c.files()[0])
    return path


def ten(c):
    """Killed at ten places, and at the very beginning."""
    want, copy = in_one_go(c), c.folder / "copy.mp4"
    id = c.e.export(path=str(copy))
    c.e.kill(); c.e.start()
    went = []
    for k in range(1, 11):
        at = FRAMES * k // 11
        c.e.until(id, after(at))
        c.e.kill()
        assert not c.files() and not copy.exists(), "a file that isn't whole"
        c.e.start()
        j = c.e.until(id, lambda j: j.get("resumedFrom"))
        assert j["goesOn"] and j["resumedFrom"] >= at, (at, j)
        went.append(f"{at}>{j['resumedFrom']}")
    j = c.e.until(id, whole)
    same(j["outputPath"], want); same(copy, want)
    assert not c.left(), c.left()
    return " ".join(went)


def worker(c):
    """Only the worker dies, twice; and somebody uses the place where the copy goes meanwhile."""
    want, copy = in_one_go(c), c.folder / "copy.mp4"
    id = c.e.export(path=str(copy))
    for at in (200, 500):
        c.e.until(id, after(at))
        os.kill(worker_of(id), signal.SIGKILL)
        time.sleep(.05)
    copy.write_text("mine")
    j = c.e.until(id, whole)
    same(j["outputPath"], want); same(j["savedAs"], want)
    assert copy.read_text() == "mine"
    return "the copy went to " + Path(j["savedAs"]).name


def damaged(c):
    want = in_one_go(c)
    id = c.e.export()
    c.e.until(id, after(500))
    c.e.kill()
    time.sleep(.3)
    with (c.work / id / "frames").open("r+b") as f:
        size = f.seek(0, 2)
        for at in (size // 5, size // 2, size // 2 + 1000):
            f.seek(at); b = f.read(1); f.seek(at); f.write(bytes([b[0] ^ 255]))
        f.truncate(size - 100)
    c.e.start()
    j = c.e.until(id, whole)
    assert j["resumedFrom"] >= 400, j
    same(j["outputPath"], want)
    return f"went on from {j['resumedFrom']}, and drew the damaged ones anew"


def changed(c):
    """Changed while nobody works on it: it starts over."""
    id = c.e.export()
    c.e.until(id, after(300))
    c.e.kill()
    time.sleep(.3)
    script = next((c.film / "blocks").rglob("script.js"))
    script.write_text(script.read_text() + "\ndocument.body.style.filter = 'invert(1)'\n")
    c.e.start()
    j = c.e.until(id, whole)
    assert j.get("startedOver") and not j.get("resumedFrom"), j
    again = c.folder / "again.mp4"
    c.e.until(c.e.export(path=str(again)), whole)
    same(j["outputPath"], again)
    return "started over"


def stopped(c):
    """Stopped by a person: it doesn't come back."""
    id, other = c.e.export(), c.e.export()
    c.e.until(id, after(50))
    c.e("cancelExport", jobId=id); c.e("cancelExport", jobId=other)
    c.e.kill(); c.e.start()
    time.sleep(.3)
    assert not c.e("listExportJobs") and not c.files() and not c.left(), c.left()
    return "stays stopped"


CASES = [ten, worker, damaged, changed, stopped]


def one(name):
    with tempfile.TemporaryDirectory(dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as folder:
        c = Case(Path(folder))
        try:
            print(f"{name}: {next(f for f in CASES if f.__name__ == name)(c)}", flush=True)
        finally:
            c.e.kill()
            time.sleep(.3)


signal.signal(signal.SIGTERM, lambda *_: sys.exit(1))
names = sys.argv[1:] or [f.__name__ for f in CASES]
if len(names) == 1:
    one(names[0])
else:
    env = dict(os.environ, AUTOMEDIA_FARM_WORKERS=str(max(2, os.cpu_count() // 2 // len(names))))
    cases = [subprocess.Popen(["nice", sys.executable, __file__, n], env=env) for n in names]
    try:
        sys.exit(max(p.wait() for p in cases))
    finally:
        for p in cases:
            p.terminate()
