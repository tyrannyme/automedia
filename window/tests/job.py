"""The whole job, as a person and an agent do it together, in the real window on a hidden screen:
python3 window/tests/job.py [PICTURES]. It leaves its pictures in the folder PICTURES."""
import http.client, json, os, shutil, socket, subprocess, sys, tempfile, threading, time, struct, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WINDOWS = os.name == "nt"      # there window/tests/on_windows.py starts these, on a desktop nobody sees
QUIET = dict(creationflags=0x08000000) if WINDOWS else {}
with socket.create_server(("127.0.0.1", 0)) as free:
    PORT = free.getsockname()[1]


def ask(path, body):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
    c.request("POST", path, json.dumps(body), {"content-type": "application/json", "accept": "application/json, text/event-stream"})
    text = c.getresponse().read().decode()
    c.close()
    return text


def api(op, **input):
    r = json.loads(ask("/api/" + op, input))
    assert r["ok"], (op, r)
    return r["data"]


def tool(name, **input):
    text = ask("/mcp", dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name=name, arguments=input)))
    r = json.loads(next((l[6:] for l in text.splitlines() if l.startswith("data: ")), text))["result"]
    return r["structuredContent"]


def row_of(path, y):
    """One row of a picture that the window wrote: red, green, blue and alpha, point by point."""
    data, at, body = Path(path).read_bytes(), 8, b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IHDR":
            w, h, deep, color = struct.unpack(">IIBB", data[at + 8:at + 18])
        if kind == b"IDAT":
            body += data[at + 8:at + 8 + size]
        at += size + 12
    row = bytearray(zlib.decompress(body)[y * (w * 4 + 1):(y + 1) * (w * 4 + 1)])
    assert (deep, color) == (8, 6) and row[0] < 2, "written another way than this reads"
    if row[0] == 1:      # each point says how it differs from the one before
        for x in range(5, len(row)):
            row[x] = (row[x] + row[x - 4]) & 255
    return [row[x:x + 4] for x in range(1, len(row), 4)]


def until(what, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        r = what()
        if r:
            return r
        time.sleep(0.05)
    raise AssertionError("waited in vain for " + what.__name__)


def window(folder, library, name, steps, env={}, opened="loop", port=None):
    script = folder / (name + ".txt")
    script.write_text("\n".join(["size 1280 800", "wait 200", *steps]) + "\n", encoding="utf-8")
    env = dict(os.environ, AUTOMEDIA_TEST_LIBRARY=str(library), AUTOMEDIA_TEST_PORT=str(port or PORT), KWIN_LOG=str(folder / "screen.log"), **env)
    said = (folder / (name + ".log")).open("w")
    if WINDOWS or sys.platform == "darwin":      # a script shows no window
        return subprocess.Popen([ROOT / "out/native" / ("automedia-window.exe" if WINDOWS else "automedia-window"), "--library", library, "--port", str(port or PORT), "--mute", "--open", opened, "--script", script], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=said, **QUIET)
    return subprocess.Popen([ROOT / "kit/tools/hidden", ROOT / "window/start", "--open", opened, "--script", str(script)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=said, start_new_session=True)


def processes():
    """All that runs now: number, the number of what started it, and its command line."""
    if WINDOWS:
        ask = "Get-CimInstance Win32_Process | Select ProcessId,ParentProcessId,CommandLine | ConvertTo-Json -Compress"
        l = json.loads(subprocess.run(["powershell", "-NoProfile", "-Command", ask], capture_output=True, **QUIET).stdout.decode(errors="replace"))
        return [(p["ProcessId"], p["ParentProcessId"], p["CommandLine"] or "") for p in l]
    l = []
    for p in Path("/proc").iterdir():
        try:
            if p.name.isdigit():
                up = next(x for x in (p / "status").read_text().splitlines() if x.startswith("PPid"))
                l.append((int(p.name), int(up.split()[1]), (p / "cmdline").read_bytes().decode(errors="replace").replace("\0", " ")))
        except (OSError, StopIteration):
            continue
    return l


def windows(script):
    """The windows that play this script now, by their numbers."""
    program = "automedia-window.exe" if WINDOWS else "automedia-window "
    return [n for n, _, line in processes() if str(script) in line and program in line]


def started(folder):
    library = folder / "library"
    subprocess.run([sys.executable, ROOT / "window/tests/library.py", library], check=True, **QUIET)
    os.environ["AUTO_PROJECTS_FILE"] = str(folder / "projects.json")      # the names of whoever runs this stay out of it
    engine = subprocess.Popen([ROOT / "out/native/automedia", "daemon", "--library", library, "--port", str(PORT)], stderr=subprocess.DEVNULL, **QUIET)

    def engine_is_up():
        try:
            return api("listCompositions")
        except OSError:
            return False
    until(engine_is_up)
    return library, engine


def job(folder, pictures):
    library, engine = started(folder)
    shot = lambda n: f"shot {pictures / n}.png"
    log = folder / "opened"
    try:
        def agent():
            r = tool("remark_wait", holder="ada", waitSeconds=25)["remark"]
            assert r["text"] == "Make the moon bigger" and r["composition"]["id"] == "loop" and r["marks"][0]["n"] == 1, r
            script = tool("read_file", compositionId="loop", path="blocks/scene/script.js")["content"]
            tool("write_file", compositionId="loop", path="blocks/scene/script.js", content=script + "\n// bigger\n")
            tool("remark_answer", remark=r["id"], holder="ada", text="It is twice as big now.")
            said.append(r["id"])

        said, failed = [], []

        def guarded():
            try:
                agent()
            except BaseException as e:
                failed.append(repr(e))

        t = threading.Thread(target=guarded)
        t.start()
        w = window(folder, library, "job", [
            "click 560 300", "type Make the moon bigger", "wait 100", shot("1-says"), "key Enter", "wait 2500", "key D", "wait 200", shot("2-answered"),
            "key V", "wait 100", "key Ctrl Shift F", "click 1180 119", "key Ctrl A", "type The sea at night", "key Enter", "wait 300", shot("3-renamed"), "key Ctrl Z", "wait 400", "key Ctrl Shift Z", "wait 400",
            "key Ctrl Enter", "wait 300", "key Ctrl E", "wait 100", shot("4-approved"), "click 1070 256", "wait 3500", shot("5-exported"), "key Tab", "wait 50",
        ], dict(AUTOMEDIA_TEST_OPEN=str(log)))
        assert w.wait(45) == 0, (folder / "job.log").read_text()
        t.join(5)
        assert said and not failed, failed
        now = api("windowOpen", compositionId="loop")
        assert now["about"]["name"] == "The sea at night", now["about"]
        assert now["approved"]
        assert [r["state"] for r in now["remarks"]] == ["done"] and now["remarks"][0]["answers"], now["remarks"]
        made = api("listExports", compositionId="loop")
        assert [m["format"] for m in made] == ["mp4"] and made[0]["bytes"] > 10000, made
        assert log.read_text().split()[0] == "open", log.read_text()   # its folder

        # words typed with no field open are meant for the agent, and never run as keys
        w = window(folder, library, "typed", ["key M", "wait 50", "click 40 200", "type approve, delete and export it", "wait 100", shot("typed-beside"), "key Enter", "wait 600",
            "key v", "wait 30", "key a", "wait 30", "key r", "wait 30", "key y", "wait 30", "type  the clouds a bit", "wait 100", shot("typed-nowhere"), "key Enter", "wait 600",
            "key m", "wait 500", "key a", "wait 400", "key k", "wait 400", "key e", "type  it warmer", "wait 100", shot("typed-slowly"), "key Enter", "wait 600",
            "wait 900", "type slower rain, 1 warmer sky", "wait 100", "key Enter", "wait 600"], dict(AUTOMEDIA_TEST_OPEN=str(log)))
        assert w.wait(30) == 0, (folder / "typed.log").read_text()
        now = api("windowOpen", compositionId="loop")
        assert [(r["text"], r["marks"]) for r in now["remarks"]][-4:] == [("approve, delete and export it", []), ("vary the clouds a bit", []), ("make it warmer", []), ("slower rain, 1 warmer sky", [])], now["remarks"]
        assert json.loads((library / "window.json").read_text())["tools"], "the M of “make” is taken back"
        assert len(api("listExports", compositionId="loop")) == 1
        w = window(folder, library, "new", ["key Ctrl N", "wait 500", shot("new"), "click 400 220", "wait 1500", shot("new-made")])
        assert w.wait(30) == 0, (folder / "new.log").read_text()
        assert api("listCompositions")[0]["name"] == "Saturday market"
        # the wall is as it was, for what follows
        api("deleteComposition", compositionId=api("listCompositions")[0]["id"])

        # killed in the middle of a sentence: it is there again
        w = window(folder, library, "killed", ["key S", "wait 300", "type And the boat", "wait 9000"])
        kept = library / "window.json"
        def the_words_are_kept():
            return "And the boat" in kept.read_text()
        until(the_words_are_kept)
        mine = windows(folder / "killed.txt")
        assert mine, "the window runs"
        for p in mine:
            os.kill(p, 9)
        w.wait(20)
        w = window(folder, library, "again", [shot("6-again"), "type  too", "key Enter", "wait 600"])
        assert w.wait(30) == 0, (folder / "again.log").read_text()

        # a click on the wall opens what is under the mouse
        w = window(folder, library, "wall", ["key Backspace", "wait 400", shot("7-wall"), "click 230 430", "wait 1500", shot("8-another")])
        assert w.wait(30) == 0, (folder / "wall.log").read_text()
        assert json.loads(kept.read_text())["open"] != "loop", kept.read_text()
        # and the wall gets its pictures, all but the broken one's
        def covers():
            return len(list(library.glob("compositions/*/.automedia/thumbnail.png"))) >= 6
        until(covers)
        assert [r["text"] for r in api("windowOpen", compositionId="loop")["remarks"]][-1] == "And the boat too"
    finally:
        engine.terminate()
        engine.wait(10)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="automedia-job-") as there:
        pictures = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(there) / "pictures"
        pictures.mkdir(parents=True, exist_ok=True)
        try:
            job(Path(there), pictures)
        except AssertionError:
            for l in Path(there).glob("*.log"):
                shutil.copy(l, pictures)
            raise
    print("the whole job: ok")
