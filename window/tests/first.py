"""The first time on a computer: the hidden browser isn't there. python3 window/tests/first.py ZIP [PICTURES]
ZIP is the browser as it is fetched. It comes slowly here, from this computer; first nobody has it, then it breaks off half
way, then the engine is killed. The window says how far it is, and in the end the picture is there."""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path
import job

ZIP, PICTURES = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
SIZE, asked = ZIP.stat().st_size, []
state = dict(ends=0, speed=0)


class Slow(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if not state["speed"]:
            return self.send_error(503)
        at = int(self.headers.get("Range", "bytes=0-").split("=")[1].split("-")[0])
        asked.append(at)
        self.send_response(206 if at else 200)
        self.send_header("Content-Length", str(SIZE - at))
        if at:
            self.send_header("Content-Range", f"bytes {at}-{SIZE - 1}/{SIZE}")
        self.end_headers()
        try:
            with ZIP.open("rb") as f:
                f.seek(at)
                while piece := f.read(state["speed"] // 50):
                    if state["ends"] and f.tell() > state["ends"]:
                        state["ends"] = 0
                        return
                    self.wfile.write(piece)
                    time.sleep(.02)
        except OSError:
            pass

    def log_message(self, *_):
        pass


def first(folder, pictures):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Slow)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    env = dict(AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH="", XDG_CACHE_HOME=str(folder / "none"), AUTOMEDIA_BROWSER_SOURCE=f"http://127.0.0.1:{server.server_port}")
    os.environ.update(env)
    library, engine = job.started(folder)
    shot = lambda n: f"shot {pictures / n}.png"
    part = lambda: next(iter((library / "cache/chromium").glob("*.part")), None)
    try:
        w = job.window(folder, library, "first", ["wait 9500", shot("1-not-there"), "key Backspace", "wait 500", shot("2-wall-not-there"), "key Escape", "wait 200", "click 1190 770", "wait 1500", shot("3-comes"), "key Backspace", "wait 500", shot("4-wall-comes"), "key Escape", "wait 8500", shot("5-there"), "key Backspace", "wait 2500", shot("6-wall-there")])
        time.sleep(9)
        state.update(speed=30_000_000, ends=SIZE // 3)

        def half_way():
            return part() and part().stat().st_size > SIZE // 2
        job.until(half_way, 30)
        engine.kill(); engine.wait()
        assert w.wait(60) == 0, [l for l in (folder / "screen.log").read_text().splitlines() if l.startswith(("Step", "waited"))]
        there = next((library / "cache/chromium").glob("*/chrome-headless-shell"))
        assert os.access(there, os.X_OK) and not part(), "it isn't unpacked"
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(["unzip", "-q", ZIP, "-d", t], check=True)
            subprocess.run(["diff", "-r", Path(t) / "chrome-headless-shell-linux64", there.parent], check=True)
        assert asked[0] == 0 and len(asked) >= 3 and all(at > 0 for at in asked[1:]), asked
        print("fetched from", asked, "of", SIZE)
    finally:
        engine.kill()
        for p in subprocess.run(["pgrep", "-f", f"daemon --library {library} "], capture_output=True, text=True).stdout.split():
            os.kill(int(p), 15)
        server.shutdown()


with tempfile.TemporaryDirectory(dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as folder:
    if PICTURES:
        PICTURES.mkdir(parents=True, exist_ok=True)
    first(Path(folder), PICTURES or Path(folder))
