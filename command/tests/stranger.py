"""What somebody new met on their first day with it, through the command line: python3 command/tests/stranger.py PROGRAM
An MP4 is never refused, a mistake that fails nowhere is found, a wrong value is named, and no scrollbar gets into a picture."""
import json, os, socket, subprocess, sys, tempfile, time
from pathlib import Path

program = Path(sys.argv[1]).resolve()
FFMPEG = os.environ.get("DECODE_FFMPEG", str(program.with_name("ffmpeg")))
PAGE = """<!doctype html><html><head><style>%s</style></head><body>%s</body></html>"""
RUN = '<canvas width="1280" height="720"></canvas><script type="module" src="script.js"></script>'
CUT = "html, body { margin: 0; overflow: hidden } canvas { display: block }"
RED = """const canvas = document.querySelector("canvas"), g = canvas.getContext("2d");
window.automedia.registerRenderer(({ %s }) => { g.clearRect(0, 0, 1280, 720); g.fillStyle = "#ff0000"; g.fillRect(400 + %s * 30, 300, 100, 100); });"""

with tempfile.TemporaryDirectory() as folder:
    os.environ["AUTO_PROJECTS_FILE"] = folder + "/projects.json"
    with socket.create_server(("127.0.0.1", 0)) as free:
        port = str(free.getsockname()[1])
    command = [str(program), "--library", folder, "--port", port]

    def run(tool, given, status=0):
        p = subprocess.run([*command, tool, "--input", json.dumps(given), "--json"], text=True, capture_output=True, timeout=30)
        assert p.returncode == status, (tool, given, p.returncode, p.stdout, p.stderr)
        return p.stdout + p.stderr if status else json.loads(p.stdout)

    def made(id, format, **more):
        job = first = run("start_export", {"compositionId": id, "format": format, **more})
        for _ in range(600):
            if job["terminal"]:
                break
            time.sleep(.1)
            job = run("get_export", {"jobId": first["jobId"]})
        assert job["phase"] == "completed", job
        return first, job

    def picture(path):
        """What colour a spot of its first picture has. It is as large as the composition, or this fails."""
        pixels = subprocess.check_output([FFMPEG, "-v", "error", "-i", path, "-frames:v", "1", "-pix_fmt", "rgba", "-c:v", "rawvideo", "-f", "rawvideo", "-"])
        assert len(pixels) == 1280 * 720 * 4, len(pixels)
        return lambda x, y: tuple(pixels[(y * 1280 + x) * 4:][:3])

    def near(a, b):
        return all(abs(x - y) < 12 for x, y in zip(a, b))

    with subprocess.Popen([*command, "daemon"], stderr=subprocess.DEVNULL) as engine:
        try:
            for _ in range(100):
                if subprocess.run([*command, "status"], capture_output=True, text=True).stdout.count(str(engine.pid)):
                    break
                time.sleep(.05)
            id = run("create_composition", {"name": "Countdown", "kind": "film"})["compositionId"]
            own = {"compositionId": id}
            run("update_settings", {**own, "width": 1280, "height": 720, "fps": 30, "durationSeconds": 1})
            asset = run("create_block", {**own, "name": "Picture"})["asset"]

            def write(name, content):
                path = {**own, "path": f"blocks/{asset}/{name}"}
                old = {"expectedEtag": run("read_file", path)["etag"]} if path["path"] in run("list_files", own)["files"] else {}
                run("write_file", {**path, "content": content, "encoding": "utf8", **old})

            def found():
                r = run("validate", own)
                assert r["ok"] == (not r["issues"]) and not any(i.get("blocksExport", True) for i in r["issues"]), r
                return {i["code"]: i["message"] for i in r["issues"]}

            write("index.html", PAGE % (CUT, RUN)); write("script.js", RED % ("frame, timeSeconds, controls", "frame"))
            assert found() == {}
            # as on the page: an MP4 of what nobody gave a background
            first, job = made(id, "mp4")
            assert "black" in first["note"] and first["background"] == "#000000" and job["background"] == "#000000", (first, job)
            at = picture(job["outputPath"]); assert near(at(20, 20), (0, 0, 0)) and near(at(450, 350), (255, 0, 0)), at(20, 20)
            first, job = made(id, "mp4", background="#3366cc")
            assert "black" not in first.get("note", "") and job["background"] == "#3366cc", first
            at = picture(job["outputPath"]); assert near(at(20, 20), (0x33, 0x66, 0xcc)), at(20, 20)
            assert run("get_composition", own)["background"] == "transparent"
            assert "#ffffff" in run("start_export", {**own, "format": "mp4", "background": "blue"}, 1)
            assert "MP4" in run("start_export", {**own, "format": "webm", "background": "#ffffff"}, 1)
            assert "folder" in run("start_export", {**own, "format": "mp4", "path": folder}, 1)
            nowhere = Path(job["outputPath"], "inside")       # no folder can be made in a file
            assert "inside" in run("start_export", {**own, "format": "mp4", "path": str(nowhere / "film.mp4")}, 1)
            # a name that isn't there, a control that isn't there
            write("script.js", RED % ("time, controls", "(time + controls.speed)"))
            f = found(); assert list(f) == ["unknown_name"] and "controls.speed" in f["unknown_name"], f
            f = [i["message"] for i in run("validate", own)["issues"]]; assert any("'time'" in m and "timeSeconds" in m for m in f) and len(f) == 2, f
            made(id, "png")
            # a page that loads nothing, and one that is too large
            write("index.html", PAGE % (CUT, "")); f = found(); assert list(f) == ["script_not_loaded"] and "script.js" in f["script_not_loaded"], f
            write("script.js", RED % ("frame", "frame")); write("index.html", PAGE % ("body { background: #00ff00 }", RUN.replace('"720"', '"900"')))
            f = found(); assert list(f) == ["page_too_large"] and "1280 × 900 and the composition 1280 × 720" in f["page_too_large"], f
            _, job = made(id, "png"); at = picture(job["outputPath"])
            assert {at(1279 - i, 360) for i in range(20)} == {(0, 255, 0)} and {at(640, 719 - i) for i in range(7)} == {(0, 255, 0)}, "a scrollbar"
            # what is wrong is called by its name, with what it may be and what came
            for tool, given, words in (
                ("update_settings", {"fps": "30"}, ("fps", "240", '"30"')), ("update_settings", {"width": 20000}, ("width", "16384", "20000")),
                ("update_settings", {"background": "#12"}, ("background", "#12")), ("start_export", {"format": "avi"}, ("format", "webm", "avi")),
                ("put_control", {"control": {"type": "number", "id": "n"}}, ("control.type", "range, color", "number")),
                ("put_control", {"control": {"type": "range", "id": "n", "label": "N", "value": "6", "min": 0, "max": 9, "step": 1}}, ("control.value", '"6"'))):
                p = subprocess.run([*command, tool, "--input", json.dumps({**own, **given})], text=True, capture_output=True)
                assert p.returncode in (1, 2) and all(w in p.stderr for w in words), (tool, given, p.stderr)
            p = subprocess.run([*command, "list_files", "--input", json.dumps(own)], text=True, capture_output=True).stdout
            long = subprocess.run([*command, "get_runtime_types"], text=True, capture_output=True).stdout
            assert len(long) > 900 and "--json for the whole" in long, long[-200:]
            usage = subprocess.run([*command, "--help"], text=True, capture_output=True).stdout
            assert "guide" in usage and "--input" in usage
        finally:
            engine.terminate(); engine.wait(timeout=10)
print("a stranger's first day: ok")
