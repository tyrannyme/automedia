"""Hold a real Chromium renderer in a synchronous load without burning CPU."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import os
import socket
import subprocess
import tempfile
import threading
import time

import psutil
from gallery import api, ready


class Gate:
    def __init__(self):
        self.entered = threading.Event()
        self.release = threading.Event()


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        gate = self.server.gates[self.path]
        gate.entered.set()
        gate.release.wait(100)
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        try:
            self.end_headers()
        except (BrokenPipeError, ConnectionResetError):
            # Killing or canceling the renderer closes its pending request.
            pass

    def log_message(self, *args):
        pass


@contextmanager
def isolated(seconds):
    with tempfile.TemporaryDirectory() as folder, ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        binary = Path("out/native/automedia" + (".exe" if os.name == "nt" else "")).resolve()
        cmd = [binary, "daemon", "--port", str(port), "--library", folder,
               "--render-slots", "2", "--export-slots", "2"]
        env = dict(os.environ, AUTOMEDIA_FRAME_TIMEOUT_SECONDS=str(seconds))
        server.gates = {}
        threading.Thread(target=server.serve_forever, daemon=True).start()
        with subprocess.Popen(cmd, env=env, stderr=subprocess.PIPE) as p:
            try:
                ready(port, p)
                yield port, Path(folder), server, psutil.Process(p.pid)
            finally:
                for gate in server.gates.values():
                    gate.release.set()
                p.terminate()
                server.shutdown()


def fixture(ctx, when):
    port, root, server, _ = ctx
    key = api(port, "createComposition", name="Timing")["id"]
    block = api(port, "createBlock", compositionId=key)
    gate = server.gates["/" + key] = Gate()
    script = root / "compositions" / key / "blocks" / block["asset"] / "script.js"
    script.write_text(f"""
        window.automedia.registerRenderer(({{frame}}) => {{
          if ({when}) {{
            const xhr = new XMLHttpRequest();
            xhr.open("GET", "http://127.0.0.1:{server.server_port}/{key}", false);
            xhr.send();
          }}
          document.body.style.background = "#123456";
        }});
    """)
    return key, gate


def start(port, key):
    return api(port, "startExport", compositionId=key, format="png", timeSeconds=.7)["id"]


def wait(port, token, phase, seconds=10):
    deadline = time.monotonic() + seconds
    while True:
        job = api(port, "getExport", jobId=token)
        if job["phase"] == phase:
            return job
        assert job["phase"] not in ("failed", "canceled", "completed"), job
        assert time.monotonic() < deadline, job
        time.sleep(.04)


def interrupt(action):
    with isolated(2 if action == "timeout" else 1800) as ctx:
        port, _, _, daemon = ctx
        key, gate = fixture(ctx, "frame > 0")
        job = start(port, key)
        assert gate.entered.wait(8), api(port, "getExport", jobId=job)
        worker, = daemon.children()
        browser, = [child for child in worker.children()
                    if "--remote-debugging-pipe" in child.cmdline()]
        t = time.monotonic()
        if action == "cancel":
            api(port, "cancelExport", jobId=job)
            wait(port, job, "canceled")
        else:
            if action == "kill":
                browser.kill()
            error = wait(port, job, "failed")["error"]["message"]
            print(action, error, flush=True)
            assert ("timed out" in error) == (action == "timeout")
            if action == "kill":
                assert "closed" in error or "lost" in error
        gone, alive = psutil.wait_procs([worker, browser], timeout=4)
        assert not [p.pid for p in alive if p.status() != psutil.STATUS_ZOMBIE]
        assert not list((ctx[1] / "compositions" / key / "exports").glob("*.png"))
        print(action, round(time.monotonic() - t, 3), "s", flush=True)


def slow():
    with isolated(1800) as ctx, ThreadPoolExecutor(5) as pool:
        port = ctx[0]
        key, shot = fixture(ctx, "frame > 0")
        token = start(port, key)
        assert shot.entered.wait(10)
        other, check = fixture(ctx, "frame === 0")
        pending = pool.submit(api, port, "validate", compositionId=other)
        assert check.entered.wait(10)
        t = time.monotonic()
        def light(i):
            doc = api(port, "createComposition", name="Light " + str(i))
            wait(port, start(port, doc["id"]), "completed", 25)
        try:
            list(pool.map(light, range(20)))
            elapsed = time.monotonic() - t
            print("20 light exports", round(elapsed, 3), "s", flush=True)
            assert elapsed < 30
            time.sleep(max(0, 63 - elapsed))
            assert not pending.done()
            assert api(port, "getExport", jobId=token)["phase"] == "capturing"
        finally:
            shot.release.set()
            check.release.set()
        assert pending.result(10)["ok"]
        assert Path(wait(port, token, "completed")["outputPath"]).stat().st_size
        print("slow frame and validation answered", round(time.monotonic()-t, 3), "s")


if __name__ == "__main__":
    for action in ("kill", "cancel", "timeout"):
        interrupt(action)
    slow()
