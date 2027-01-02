"""From one Automedia to the next, as it happens to a person, on a hidden screen with copies of everything:
  update.py public FIRST.AppImage [- [LIBRARY [PICTURES]]]   a published one updates itself to what GitHub offers now
  update.py old OLD.AppImage [- [LIBRARY [PICTURES]]]        the same for 0.8.0, which had another window
  update.py next FIRST NEXT [LIBRARY [PICTURES]]             the AppImage in the folder FIRST updates itself to the one in NEXT
  update.py busy FIRST NEXT ["" [PICTURES]]                  the same while a film is made: it waits for that, and goes on by itself
  update.py words FIRST NEXT ["" [PICTURES]]                 the same in the middle of writing a remark: it waits, and nothing of it is lost
FIRST and NEXT are trials, made by window/package with --test-feed http://127.0.0.1:39750/feed. Nothing here tells a program where to look
for updates: once this did, and hid that 0.8.0 had no address on Windows. LIBRARY is copied first, and has to be the same after."""
import base64, functools, hashlib, http.server, json, os, shutil, signal, socket, struct, subprocess, sys, tempfile, threading, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FEED, PORT = 39750, 28751      # not where the system takes ports for others, 32768 and up
UP, DOWN = "ctrl0", "ctrl1"
started = []


def health():
    try:
        return json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/health", timeout=1))
    except (OSError, ValueError):
        return None


def until(what, seconds=15):
    end = time.time() + seconds
    while time.time() < end:
        r = what()
        if r:
            return r
        time.sleep(0.05)
    raise AssertionError("waited in vain for " + getattr(what, "__name__", "it"))


def kept(library):
    """What a person has: everything in the compositions but the small pictures, which are drawn again."""
    return {p.relative_to(library).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((library / "compositions").rglob("*"))
            if p.is_file() and "/.automedia/" not in p.as_posix() and p.name not in (".lock", ".projects.json") and "/exports/" not in p.as_posix() and p.name != ".agent-activity.jsonl"}


class Page:
    """The window of 0.8.0, by its own debugging port."""

    def __init__(self, port):
        def pages():
            try:
                return [p for p in json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=1)) if p["type"] == "page"]
            except (OSError, ValueError):
                return []
        url = until(pages)[0]["webSocketDebuggerUrl"]
        self.s = socket.create_connection(("127.0.0.1", port), 10)
        self.s.sendall(f"GET /{url.split('/', 3)[3]} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.f = self.s.makefile("rb")
        while self.f.readline().strip():
            pass

    def run(self, code):
        data = json.dumps(dict(id=1, method="Runtime.evaluate", params=dict(expression=code, awaitPromise=True, returnByValue=True))).encode()
        mask = os.urandom(4)
        self.s.sendall(b"\x81" + (bytes([128 | len(data)]) if len(data) < 126 else b"\xfe" + struct.pack(">H", len(data))) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        while True:
            n = self.f.read(2)[1]
            n = struct.unpack(">H", self.f.read(2))[0] if n == 126 else struct.unpack(">Q", self.f.read(8))[0] if n == 127 else n
            r = json.loads(self.f.read(n))
            if r.get("id") == 1:
                assert "exceptionDetails" not in r["result"], r
                return r["result"]["result"].get("value")


def start(*a, **k):
    started.append(subprocess.Popen(*a, **k))
    return started[-1]


def shot(folder, name):
    subprocess.run([ROOT / "kit/tools/picture", folder / f"{name}.png"], check=True, timeout=15, stdout=subprocess.DEVNULL)


def act(*steps):
    subprocess.run([ROOT / "build/inject", *steps], check=True, timeout=20)


def seen(folder, library, app, name, version):
    """The new one is there: its engine answers, and it has the library."""
    def its_engine():
        h = health()
        return h if h and h["version"] == version and h["library"] == str(library) else None
    try:
        h = until(its_engine)
    except AssertionError:
        shot(folder, name + "-missing")
        print("the window:", app.poll(), "the engine:", health())
        print("\n".join(l for l in subprocess.run(["ps", "-eo", "pid,ppid,etimes,args"], capture_output=True, text=True).stdout.splitlines() if str(folder) in l or "trialmedia" in l.lower()))
        raise
    time.sleep(2.5)
    shot(folder, name)
    assert app.poll() is None, "the window is gone"
    return h


def from_old(folder, library):
    env = dict(os.environ, AUTOMEDIA_LOOPBACK_PORT=str(PORT), AUTOMEDIA_CDP_PORT=str(PORT + 1), AUTOMEDIA_LIBRARY=str(library))
    log = (folder / "app.log").open("w")
    app = start([folder / "Automedia-0.8.0.AppImage", f"--user-data-dir={library}", "--ozone-platform=wayland"], env=env, stdout=log, stderr=log)
    page = Page(PORT + 1)
    assert health()["version"] == "0.8.0"
    state = lambda: page.run("window.studio?.updates.get()") or dict(status="")
    found = until(lambda: (s := state())["status"] == "available" and s)
    shot(folder, "1-offered")
    page.run("window.studio.updates.download()")
    until(lambda: state()["status"] == "ready")
    shot(folder, "2-ready")
    page.run("void window.studio.updates.install()")
    app.wait(15)
    new = folder / f"Automedia-{found['version']}.AppImage"
    until(new.exists)
    assert not (folder / "Automedia-0.8.0.AppImage").exists(), "the old one is still there"
    # 0.8.0 opens the next one itself where it can. Where it can't, the person does.
    left = time.time()
    while not health() and time.time() < left + 4:
        time.sleep(0.05)
    print(f"opened by itself: {bool(health())}, {time.time() - left:.1f} s after the old one closed")
    app = start([new], env=env, stdout=log, stderr=log)
    return app, found["version"]


def ask(op, **input):
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/{op}", json.dumps(input).encode(), {"content-type": "application/json"}), timeout=5))
    except urllib.error.HTTPError as e:
        raise AssertionError((op, input, e.read().decode()[:600])) from None
    assert r["ok"], r
    return r["data"]


def offered(name):
    """The version that GitHub offers now."""
    return json.load(urllib.request.urlopen(f"https://github.com/tyrannyme/automedia/releases/latest/download/{name}", timeout=15))["version"]


def from_first(folder, library, how):
    log = (folder / "app.log").open("w")
    image = next(folder.glob("*.AppImage"))
    before = image.stat().st_ino
    app = start([image, "--library", library, "--port", str(PORT), *(["--open", "loop"] if how == "words" else [])], stdout=log, stderr=log)
    first = until(health)["version"]
    time.sleep(4)
    shot(folder, "1-offered")
    k = lambda *codes: sum((["k" + str(c), "w60"] for c in codes), [])
    if how == "words":
        act(*k(31), "w300", *k(50, 24, 24, 49), "k28", "w900", *k(31), "w300", *k(31, 20, 30, 19), "w300")       # "moon" is sent, and "star" is being written
        assert [r["text"] for r in ask("windowOpen", compositionId="loop")["remarks"]] == ["moon"]
    act(DOWN, "k37", UP, "w500", *k(22, 25, 32, 30, 20, 18), "w300", "k28", "w700")
    shot(folder, "2-asks")
    act("k28", "w9000" if how == "public" else "w1500")      # a published one comes over the network
    if how == "busy":
        id = ask("startExport", compositionId="paper-boat", format="mp4")["id"]
        act("w600")
    shot(folder, "3-here")
    act("k28", "w200")
    if how == "words":
        time.sleep(2.5)
        shot(folder, "3-waits")
        assert app.poll() is None and image.stat().st_ino == before, "it did not wait for the words"
        act("k1", "w300", "k1", "w300")      # the question goes, and the remark is left for later
    if how == "busy":
        seen, last = 0, {}
        while True:
            try:
                now = ask("getExport", jobId=id)
            except OSError:                              # its engine is gone already
                break
            if now["phase"] in ("completed", "failed"):
                break
            assert app.poll() is None and image.stat().st_ino == before, "it did not wait"
            seen, last = seen + 1, now
            if seen == 5:
                shot(folder, "3-waits")
            time.sleep(0.05)
        films = list((library / "compositions/paper-boat/exports").glob("*.mp4"))
        assert seen > 5 and len(films) == 1 and films[0].stat().st_size > 100000, (seen, last, films)
        print(f"it waited for the film: looked at {seen} times, the last time at picture {last.get('frame')} of {last.get('frames')}")
    until(lambda: image.stat().st_ino != before, 20)
    version = offered("latest-linux.yml") if how == "public" else json.loads(next((folder / "feed").rglob("latest-linux.yml")).read_text())["version"]
    assert version != first
    return app, version


def inside(how, folder, library):
    app = None
    try:
        app, version = from_old(folder, library) if how == "old" else from_first(folder, library, how)
        h = seen(folder, library, app, "4-new", version)
        if how == "words":
            kept = json.loads((library / "window.json").read_text())
            assert [w["text"] for w in kept["words"]] == ["star"], kept
            act(DOWN, "k44", UP, "w900")      # what was sent before the update can be taken back after it
            shot(folder, "5-undone")
            assert ask("windowOpen", compositionId="loop")["remarks"] == [], "the undo steps are gone"
            print("the words and the undo steps came along")
        print("now", version, "with its engine", h["bundle"])
        # the window goes, and the engine stays with all its files
        app.terminate()
        app.wait(10)
        time.sleep(1)
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/getRuntimeCatalog", b"{}", {"content-type": "application/json"}), timeout=5))
        assert r["ok"] and Path(h["bundle"]).with_name("ffmpeg").exists(), "the engine lost its files"
        cli = Path(os.environ["XDG_DATA_HOME"]) / ("trialmedia" if how in ("next", "busy", "words") else "automedia") / "cli"
        t = time.time()
        said = subprocess.run([cli, "status", "--port", str(PORT)], capture_output=True, text=True, timeout=10)
        assert json.loads(said.stdout)["version"] == version, said
        print(f"the command answers in {time.time() - t:.2f} s")
    finally:
        for p in started:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(5)
                except subprocess.TimeoutExpired:
                    p.kill()
        h = health()
        if h:
            os.kill(h["pid"], signal.SIGTERM)


def main():
    how, first = sys.argv[1], Path(sys.argv[2]).resolve()
    new = Path(sys.argv[3]).resolve() if how in ("next", "busy", "words") else None
    given = Path(sys.argv[4]).resolve() if len(sys.argv) > 4 and sys.argv[4] else None
    pictures = Path(sys.argv[5]).resolve() if len(sys.argv) > 5 else None
    base = ROOT / "out"
    with tempfile.TemporaryDirectory(prefix="update-", dir=base) as tmp:
        folder = Path(tmp)
        library = folder / "library"
        if given:
            subprocess.run(["cp", "-a", "--reflink=auto", given, library], check=True)
        else:
            subprocess.run([sys.executable, ROOT / "window/tests/library.py", library], check=True)
        if how == "busy":
            about = library / "compositions/paper-boat/composition.json"
            about.write_text(json.dumps(dict(json.loads(about.read_text()), width=1920, height=1080, fps=45, durationSeconds=5)))
        had = kept(library)
        feed = folder / "feed"
        feed.mkdir()
        if new:
            facts = json.loads((new / "latest-linux.yml").read_text())
            at = feed / "feed/latest/download"
            (feed / f"feed/download/v{facts['version']}").mkdir(parents=True)
            shutil.copy(new / facts["path"], feed / f"feed/download/v{facts['version']}")
            shutil.copytree(new, at, dirs_exist_ok=True)
        shutil.copy(first if first.is_file() else next(first.glob("*.AppImage")), folder / "Automedia-0.8.0.AppImage")
        (folder / "Automedia-0.8.0.AppImage").chmod(0o755)

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", FEED), functools.partial(Quiet, directory=feed))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        env = {k: v for k, v in os.environ.items() if not k.startswith(("APPIMAGE", "APPDIR", "GSETTINGS_SCHEMA", "LD_LIBRARY_PATH"))}
        env["AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH"] = os.environ.get("AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH") or str(next(Path.home().glob(".cache/ms-playwright/chromium_headless_shell-*/*/chrome-headless-shell")))
        env["KWIN_LOG"] = str(folder / "screen.log")
        said = (folder / "said.log").open("w")
        r = subprocess.run([ROOT / "kit/tools/hidden", sys.executable, __file__, "inside", how, folder, library], cwd=ROOT, env=env, timeout=50, stdout=said, stderr=subprocess.STDOUT)
        server.shutdown()
        if pictures:
            pictures.mkdir(parents=True, exist_ok=True)
            for p in [*folder.glob("*.png"), *folder.glob("*.log")]:
                shutil.copy(p, pictures)
        print((folder / "said.log").read_text(), end="")
        if r.returncode:
            print((folder / "screen.log").read_text()[-2500:])
        assert r.returncode == 0
        has = kept(library)
        other = [k for k in had.keys() | has.keys() if had.get(k) != has.get(k) and not (how == "words" and "/.remarks/" in k)]
        assert not other, other[:20]
        print(f"the library is as it was: {len(had)} files")


if __name__ == "__main__":
    if sys.argv[1] == "inside":
        assert os.environ["XDG_RUNTIME_DIR"].startswith("/tmp/ab."), "only on the hidden screen"
        inside(sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
    else:
        main()
