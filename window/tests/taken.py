"""The port that the window asks for belongs to something else. The window finds its own library all the same:
python3 window/tests/taken.py [PICTURES]"""
import json, os, signal, subprocess, sys, tempfile, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import job
from job import PORT, ROOT, started, window


def health(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=0.3) as r:      # Windows tries for 2 s where nobody is
            return json.load(r)
    except (OSError, ValueError):
        return None


def engine_of(library):
    return next((h for p in range(PORT, PORT + 20) if (h := health(p)) and h.get("library") == str(library)), None)


def stop(library):
    h = engine_of(library)
    if h:
        os.kill(h["pid"], signal.SIGTERM)
        job.until(lambda: engine_of(library) is None or None)


# an engine of another version, with this library, that makes a file for some seconds
OLDER = '''
import json, os, sys, time
from http.server import BaseHTTPRequestHandler, HTTPServer
end = time.time() + 4
class Answer(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps(dict(name="automedia", version="0.0.1", pid=os.getpid(), library=sys.argv[2], busy=time.time() < end)).encode()
        self.send_response(200); self.send_header("content-length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
HTTPServer(("127.0.0.1", int(sys.argv[1])), Answer).serve_forever()
'''


def tests(folder, pictures):
    shot = lambda n: f"shot {pictures / n}.png"
    mine = folder / "mine" / "library"
    subprocess.run([sys.executable, ROOT / "window/tests/library.py", mine], check=True)
    # another library's engine
    (folder / "other").mkdir()
    other, engine = started(folder / "other")
    try:
        w = window(folder, mine, "other", ["key Backspace", "wait 1200", shot("taken")])
        assert w.wait(30) == 0, (folder / "other.log").read_text()
        h = engine_of(mine)
        assert h and health(PORT)["library"] == str(other), "both have their engine"
        # the window finds the engine it left, though the first port is asked for again
        w = window(folder, mine, "again", ["wait 500"])
        assert w.wait(30) == 0
        assert engine_of(mine)["pid"] == h["pid"]
        assert json.loads((mine / "window.json").read_text())["wall"] is False
    finally:
        engine.terminate()
        engine.wait(10)
        stop(mine)

    # a program that isn't Automedia
    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"hello")

        def log_message(self, *a):
            pass
    page = HTTPServer(("127.0.0.1", PORT), Page)
    threading.Thread(target=page.serve_forever, daemon=True).start()
    try:
        w = window(folder, mine, "page", ["wait 800", shot("page")])
        assert w.wait(30) == 0 and engine_of(mine)
    finally:
        page.shutdown()
        page.server_close()
        stop(mine)

    # an older Automedia that is busy is waited for, and then replaced
    old = subprocess.Popen([sys.executable, "-c", OLDER, str(PORT), str(mine)])
    try:
        job.until(lambda: health(PORT))
        w = window(folder, mine, "older", ["key Backspace", "wait 1000", shot("older"), "wait 6000", shot("older-gone")])
        assert w.wait(30) == 0, (folder / "older.log").read_text()
        old.wait(5)                     # it never ends by itself
        assert engine_of(mine)["version"] != "0.0.1"
    finally:
        old.kill()
        stop(mine)


with tempfile.TemporaryDirectory(prefix="automedia-taken-") as there:
    pictures = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(there) / "pictures"
    pictures.mkdir(parents=True, exist_ok=True)
    tests(Path(there), pictures)
print("a port that is taken: ok")
