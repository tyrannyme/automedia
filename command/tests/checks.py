"""What a finished export says about itself, and whether it is true: python3 command/tests/checks.py PROGRAM [SECONDS]
The long film flashes as it clicks, near its start and near its end: a sound that comes late or drifts is seen. In its middle is a
hard cut with a thin line, small letters and a soft gradient: the same piece of it has to look the same as before the export."""
import array, json, math, os, socket, struct, subprocess, sys, tempfile, time, urllib.request, wave, zipfile
from pathlib import Path

program = Path(sys.argv[1]).resolve()
LONG = int(sys.argv[2]) if len(sys.argv) > 2 else 240
FPS, W, H = 30, 640, 360
FFMPEG = os.environ.get("DECODE_FFMPEG", str(program.with_name("ffmpeg")))
with socket.create_server(("127.0.0.1", 0)) as free:
    PORT = free.getsockname()[1]
PAGE = """<!doctype html><html><head><style>html,body{margin:0;height:100%;overflow:hidden}canvas{display:block}</style></head>
<body><canvas width="WIDTH" height="HEIGHT"></canvas><script type="module">SCRIPT</script></body></html>"""
CLICKS = [1, 2, 3, LONG - 4, LONG - 3, LONG - 2]
CUT = LONG // 2
SCENE = """
const c = document.querySelector("canvas"), g = c.getContext("2d", { alpha: false });
const clicks = %s;
window.automedia.registerRenderer(({ timeSeconds: t }) => {
  const f = Math.round(t * %d), second = f >= %d;
  const s = g.createLinearGradient(0, 0, 640, 0);
  s.addColorStop(0, second ? "#203040" : "#604030"); s.addColorStop(1, second ? "#2c4054" : "#705040");
  g.fillStyle = s; g.fillRect(0, 0, 640, 360);
  g.fillStyle = "#ffffff"; g.fillRect(100 + (f %% 200), 40, 1, 120);
  g.font = "9px sans-serif"; g.fillText(second ? "small letters after the cut 0123" : "small letters before the cut 9876", 340, 100);
  if (clicks.some((k) => f >= k * %d && f < k * %d + 3)) { g.fillStyle = "#ffffff"; g.fillRect(0, 200, 640, 160); }
});
""" % (CLICKS, FPS, CUT * FPS, FPS, FPS)


def api(op, **input):
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{PORT}/api/{op}", json.dumps(input).encode(), {"content-type": "application/json"}), timeout=120))
    except urllib.error.HTTPError as e:
        raise AssertionError((op, e.read().decode()[:2000])) from None
    assert r["ok"], (op, r)
    return r["data"]


def sound(path, seconds, at=(), rate=44100, loud=20000):
    """Clicks of 5 ms, at another rate than the export's: a wrong one drifts."""
    pcm = array.array("h", bytes(2 * int(seconds * rate)))
    for t in at:
        for i in range(rate // 200):
            pcm[round(t * rate) + i] = int(loud * math.sin(i / rate * 2 * math.pi * 1000))
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, rate, 0, "NONE", ""))
        w.writeframes(pcm.tobytes())


def make(name, seconds, script="", clicks=None, **settings):
    """One with a picture, and with sound if there are clicks."""
    id = api("createComposition", name=name)["id"]
    api("updateSettings", compositionId=id, **dict(dict(width=W, height=H, fps=FPS, durationSeconds=seconds, background="#000000"), **settings))
    t = api("createBlock", compositionId=id, name="Picture")
    t = t.get("track", t)
    file = f"blocks/{t['asset']}/index.html"
    api("writeFile", compositionId=id, path=file, encoding="utf8", expectedEtag=api("readFile", compositionId=id, path=file)["etag"], content=PAGE.replace("WIDTH", str(W)).replace("HEIGHT", str(H)).replace("SCRIPT", script))
    api("putTrack", compositionId=id, track=dict(t, duration=seconds))
    if clicks is not None:
        sound(library / "compositions" / id / "assets/clicks.wav", seconds, clicks)
        api("putTrack", compositionId=id, track=dict(id="clicks", kind="audio", asset="clicks.wav", name="Clicks", color="#3B82F6", start=0, duration=seconds, trimStart=0, rate=1, volume=1, mute=False, lane=1))
    api("updateSettings", compositionId=id, durationSeconds=seconds)
    return id


def export(id, format, **more):
    j = api("startExport", compositionId=id, format=format, **more)
    seen = []
    while not j["terminal"]:
        assert j["phase"] not in ("completed", "failed", "canceled"), j
        seen.append(j["phase"])
        time.sleep(0.05)
        j = api("getExport", jobId=j["id"])
    assert j["phase"] in ("completed", "failed", "canceled"), j
    assert j["phase"] != "completed" or Path(j["outputPath"]).stat().st_size, j
    return j


def decoded(file, *how):
    r = subprocess.run([FFMPEG, "-v", "error", "-nostdin", "-i", str(file), *how, "pipe:1"], capture_output=True)
    assert r.returncode == 0, r.stderr.decode()[-2000:]
    return r.stdout


def far(a, b, x, y, w, h, moved=0):
    """How far two pictures lie apart in one piece, in brightness: in the middle, and at most."""
    light = lambda p, i: 0.2126 * p[3 * i] + 0.7152 * p[3 * i + 1] + 0.0722 * p[3 * i + 2]
    d = [abs(light(a, W * j + i + moved) - light(b, W * j + i)) for j in range(y, y + h) for i in range(x, x + w)]
    return sum(d) / len(d), max(d)


with tempfile.TemporaryDirectory(dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as folder:
    library = Path(folder) / "library"
    e = subprocess.Popen([program, "daemon", "--library", library, "--port", str(PORT)], stderr=subprocess.DEVNULL)
    try:
        for _ in range(200):
            try:
                api("listCompositions")
                break
            except OSError:
                time.sleep(0.02)
        draw = SCENE.replace(f"f >= {CUT * FPS}", "f >= 20")
        short = make("Short", 2, draw, [0.5, 1.5])
        for format in ("mp4", "webm", "gif", "webp", "wav", "mp3", "ogg"):
            j = export(short, format)
            assert j["phase"] == "completed", j
            c = j["checked"]
            print(format, json.dumps(c))
            if format in ("mp4", "webm", "gif", "webp"):
                assert c["frames"] == dict(expected=60, found=60), c
            if format in ("gif", "webp"):
                assert "sound" not in c, c
            else:
                assert c["sound"]["expected"] and not c["sound"]["silent"] and abs(c["sound"]["seconds"] - 2) <= 0.15 and -12 < c["sound"]["loudestDb"] < 0 and "warning" not in c, c
        # a picture that never changes has all its frames too, also when they come faster than a GIF counts
        for fps in (30, 60):
            still = make(f"Still {fps}", 1, "", fps=fps)
            for format in ("gif", "webp", "mp4"):
                j = export(still, format)
                assert j["phase"] == "completed" and j["checked"]["frames"] == dict(expected=fps, found=fps), (fps, format, j)
            assert j["checked"]["sound"] == dict(expected=False), j
        # nothing to be heard in the tracks for sound: delivered, and said
        c = export(make("Silent", 1, "", []), "mp4")["checked"]
        assert c["sound"]["silent"] and "warning" in c and "loudestDb" not in c["sound"], c
        assert "checked" not in export(short, "png", timeSeconds=0.5)
        j = api("startExport", compositionId=short, format="webm")
        assert api("cancelExport", jobId=j["id"])["terminal"] and api("getExport", jobId=j["id"])["phase"] == "canceled"

        # an end nobody expects is said before anything is made
        api("updateSettings", compositionId=short, durationSeconds=6)
        j = api("startExport", compositionId=short, format="mp4")
        assert "ends at 6" in j["note"] and "after 2" in j["note"], j
        api("cancelExport", jobId=j["id"])
        # a saved file says what is in it, and what isn't
        api("windowRemark", compositionId=short, act="make", text="Brighter", view=dict(time=0), marks=[])
        r = api("saveProject", compositionId=short, path=str(Path(folder) / "copy"))
        inside = [n for n in zipfile.ZipFile(r["path"]).namelist() if n != "automedia.json" and not n.startswith(".")]
        assert r["files"] == len(inside) and r["bytes"] == Path(r["path"]).stat().st_size and r["leftOut"] == dict(exports=len(api("listExports", compositionId=short)), remarks=1) and r["leftOut"]["exports"] >= 7, (r, inside)

        # the long one
        id = make("Long", LONG, SCENE, CLICKS)
        t = time.time()
        j = export(id, "mp4")
        assert j["phase"] == "completed" and j["checked"]["frames"]["found"] == LONG * FPS, j
        print(f"{LONG} s made in {time.time() - t:.0f} s")
        film = j["outputPath"]
        small = decoded(film, "-map", "0:v:0", "-fps_mode", "passthrough", "-s", "32x18", "-pix_fmt", "gray", "-f", "rawvideo")
        light = [sum(small[576 * n + 32 * 12:576 * n + 576]) / 192 for n in range(len(small) // 576)]
        flashes = [n / FPS for n in range(1, len(light)) if light[n] > 200 >= light[n - 1]]
        pcm = array.array("h", decoded(film, "-map", "0:a:0", "-ac", "1", "-ar", "48000", "-f", "s16le"))
        clicks, quiet = [], 48000
        for at in range(0, len(pcm), 48):
            if max(pcm[at:at + 48]) > 1500:
                if quiet > 24000:
                    clicks.append(next(i for i in range(at, at + 48) if pcm[i] > 700) / 48000)
                quiet = 0
            else:
                quiet += 48
        assert flashes == CLICKS and len(clicks) == len(CLICKS), (flashes, clicks)
        apart = [1000 * (c - f) for c, f in zip(clicks, flashes)]
        print("sound after picture, ms:", " ".join(f"{a:+.1f}" for a in apart))
        assert max(map(abs, apart)) < 1000 / FPS / 2, "the sound is not where the picture is"
        assert abs(sum(apart[3:]) - sum(apart[:3])) / 3 < 2, "the sound drifts"
        # the same piece of the picture, before the export and in the film, on both sides of the cut
        pieces = dict(line=(90, 40, 220, 120), letters=(336, 88, 160, 18), gradient=(0, 180, 640, 100))
        for n in (CUT * FPS - 1, CUT * FPS):
            before = decoded(export(id, "png", timeSeconds=n / FPS)["outputPath"], "-pix_fmt", "rgb24", "-f", "rawvideo")
            after = decoded(film, "-ss", f"{(n - 0.5) / FPS:.4f}", "-map", "0:v:0", "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo")
            assert len(before) == len(after) == W * H * 3, (len(before), len(after))
            for name, (x, y, w, h) in pieces.items():
                mean, most = far(before, after, x, y, w, h)
                aside = far(before, after, x, y, w, h, 1)[1]
                print(f"picture {n}, {name}: {mean:.2f} apart, at most {most:.0f}. One pixel aside it would be {aside:.0f}")
                assert most <= 6 if name == "gradient" else most < aside / 3, "the film doesn't look like the preview"
    finally:
        e.kill()
        e.wait()
print("checks: ok")
