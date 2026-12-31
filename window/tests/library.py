"""Makes a library to work and test with, in a folder that must be new or was made by this.

python3 window/tests/library.py FOLDER [--many N]: "The paper boat" (1080p, 48 s, sound, five parts), the same at 4K,
a short loop, a still, one whose picture flashes as its sound clicks, one with a see-through ground, one that is broken, and N small ones."""
import argparse, json, math, shutil, struct, wave
from pathlib import Path

HERE = Path(__file__).parent
PARTS = [("Shore", 0, 9), ("Out to sea", 9, 11), ("Storm", 20, 12), ("Night", 32, 8), ("Home", 40, 8)]
PAPER = {"day": ["#ffffff", "#dfe4ea", "#c9d1da"], "dusk": ["#d9dfe9", "#b1bccb", "#99a6b8"], "night": ["#c3cbe4", "#8f9bc0", "#7683ab"], "gold": ["#fff6e6", "#f0d6b4", "#dfba92"]}


def sea(top, low):
    mix = lambda a, b, s: "#" + "".join(f"{round(int(a[i:i+2],16)*(1-s)+int(b[i:i+2],16)*s):02x}" for i in (1, 3, 5))
    return [[mix(top, low, k / 5), mix(top, low, min(1, k / 5 + .35))] for k in range(6)]


SCENES = {
    "Shore": dict(sky=["#5fb2dc", "#aedcea", "#f6e9cb"], light=[430, 190, 58, "#fff3cf"], falls=0, clouds=[[300, 150, 1.1, "#ffffffd0"], [1150, 110, .8, "#ffffffb8"], [1700, 260, .6, "#ffffffa0"]], wind=9, land=["#6d9c78", "#d5483b"], sea=sea("#6fb9cc", "#1f6780"), foam="#ffffff70", wild=.8, drift=-6, paper=PAPER["day"]),
    "Out to sea": dict(sky=["#3a93cf", "#86c6e4", "#d8eef0"], light=[1480, 170, 52, "#fff8dd"], falls=0, clouds=[[200, 230, 1.3, "#ffffffd8"], [820, 130, .9, "#ffffffc0"], [1500, 330, .7, "#ffffff98"]], wind=22, land=None, sea=sea("#4aa3c4", "#134f70"), foam="#ffffff80", wild=1.25, drift=14, paper=PAPER["day"]),
    "Storm": dict(sky=["#1b2531", "#34465a", "#62798a"], light=[960, -200, 40, "#8fa3b4"], falls=0, clouds=[[100, 120, 2.2, "#273340e8"], [760, 70, 2.6, "#2e3c4ae8"], [1450, 140, 2.3, "#222d39e8"], [1900, 60, 2, "#303e4de8"]], wind=70, land=None, sea=sea("#3f6174", "#0e2430"), foam="#d6e6ee80", wild=3, drift=-10, flash=True, paper=PAPER["dusk"]),
    "Night": dict(sky=["#0b1230", "#1c2a57", "#3f5283"], light=[1420, 230, 74, "#f5edcb"], falls=0, clouds=[[500, 330, .9, "#2b3a6a90"]], wind=5, land=None, stars=True, sea=sea("#2c4675", "#0a1533"), foam="#b9c8ff48", wild=.7, drift=8, paper=PAPER["night"]),
    "Home": dict(sky=["#e4805a", "#f4b57a", "#fde3ae"], light=[620, 400, 82, "#fff0c0"], falls=14, clouds=[[380, 170, 1.2, "#ffe2c0b0"], [1250, 130, .9, "#ffd9b6a0"]], wind=8, land=["#6a5668", "#c8433c"], sea=sea("#d9936f", "#3c4c6d"), foam="#ffe9cd80", wild=.75, drift=20, paper=PAPER["gold"]),
}
PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8" /><title>{name}</title><style>{css}</style></head>
<body>{body}<script type="module" src="script.js"></script></body></html>
"""
FULL = "html,body{margin:0;height:100%;overflow:hidden;background:transparent}canvas{display:block;width:100vw;height:100vh}"
TEXT = "html,body{margin:0;height:100%;overflow:hidden;background:transparent}#words{position:absolute;left:0;right:0;text-align:center;color:#fff;font-family:Georgia,'Noto Serif',serif;text-shadow:0 .03em .25em #0007}.title{top:24vh;font-size:11vh}.voice{bottom:7vh;font-size:3.4vh;font-style:italic}"


def block(root, name, title, css, body, script, **files):
    d = root / "blocks" / name
    d.mkdir(parents=True)
    (d / "index.html").write_text(PAGE.format(name=title, css=css, body=body))
    (d / "style.css").write_text("")
    shutil.copyfile(HERE / "film" / script, d / "script.js")
    for f, v in files.items():
        (d / (f + ".json")).write_text(json.dumps(v))


def save(library, id, name, w, h, fps, seconds, tracks, markers=(), controls=(), background="#101014"):
    root = library / "compositions" / id
    for d in ("assets", "blocks", "music", "exports"):
        (root / d).mkdir(parents=True, exist_ok=True)
    stamp = "2026-01-01T00:00:00.000Z"
    doc = dict(version=3, id=id, name=name, width=w, height=h, fps=fps, durationSeconds=seconds, background=background, createdAt=stamp, updatedAt=stamp)
    for f, v in (("composition", doc), ("media", dict(tracks=tracks, markers=list(markers))), ("controls", dict(controls=list(controls)))):
        (root / (f + ".json")).write_text(json.dumps(v, indent=2) + "\n")
    return root


def track(id, kind, asset, name, start, long, lane, color="#3B82F6", **more):
    return dict(dict(id=id, kind=kind, asset=asset, name=name, color=color, start=start, duration=long, trimStart=0, rate=1, volume=1, mute=kind == "block", lane=lane), **more)


def film(library, id, name, w, h, fps=30):
    tracks, marks = [], []
    root = library / "compositions" / id
    for i, (part, start, long) in enumerate(PARTS):
        block(root, f"scene{i}", part, FULL, "<canvas></canvas>", "scene.js", scene=SCENES[part])
        tracks.append(track(f"scene{i}", "block", f"scene{i}", part, start, long, 0))
        marks.append(dict(id=f"part{i}", timeSeconds=start, label=part))
    words = [("title", "The paper boat", 1, 5, 1), ("title", "Home", 42, 5, 1), ("voice", "It was only a page from a notebook.", 5, 4, 3), ("voice", "But it had somewhere to be.", 10.5, 4.5, 3), ("voice", "Hold on, little one.", 24, 4, 3), ("voice", "And the light found it.", 36, 3.5, 3)]
    for i, (kind, text, start, long, lane) in enumerate(words):
        block(root, f"words{i}", text, TEXT, '<div id="words"></div>', "title.js", words=dict(kind=kind, text=text, long=long))
        tracks.append(track(f"words{i}", "block", f"words{i}", text, start, long, lane, "#F59E0B" if kind == "title" else "#10B981"))
    block(root, "rain", "Rain", FULL, "<canvas></canvas>", "rain.js")
    tracks.append(track("rain", "block", "rain", "Rain", 18.5, 14, 2, "#64748B"))
    (root / "music/harbour").mkdir(parents=True)
    shutil.copyfile(HERE / "film/pattern.js", root / "music/harbour/pattern.js")
    tracks.append(track("harbour", "music", "harbour", "Harbour music", 0, 48, 4, "#8B5CF6", volume=.8))
    save(library, id, name, w, h, fps, 48, tracks, marks)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("folder", type=Path)
    a.add_argument("--many", type=int, default=0)
    o = a.parse_args()
    made = o.folder / ".made-by-tests"
    if o.folder.exists() and any(o.folder.iterdir()) and not made.exists():
        raise SystemExit(f"{o.folder} isn't empty and wasn't made by this")
    shutil.rmtree(o.folder, ignore_errors=True)
    o.folder.mkdir(parents=True)
    made.write_text("")
    ids = ["paper-boat", "paper-boat-4k", "loop", "poster", "badge", "flash", "broken"]
    film(o.folder, "paper-boat", "The paper boat", 1920, 1080)
    film(o.folder, "paper-boat-4k", "The paper boat, 4K", 3840, 2160)
    for id, name, w, h, fps, long, scene in (("loop", "Sea loop", 1280, 720, 30, 3, "Night"), ("poster", "Harbour poster", 1200, 1600, 1, 1, "Home")):
        root = o.folder / "compositions" / id
        block(root, "scene", name, FULL, "<canvas></canvas>", "scene.js", scene=SCENES[scene])
        save(o.folder, id, name, w, h, fps, long, [track("scene", "block", "scene", name, 0, long, 0)])
    root = o.folder / "compositions/badge"
    block(root, "words", "Badge", TEXT, '<div id="words"></div>', "title.js", words=dict(kind="title", text="Ahoy", long=2))
    save(o.folder, "badge", "Ahoy badge", 512, 512, 30, 2, [track("words", "block", "words", "Badge", 0, 2, 0)], background="transparent")
    # on every whole second: a white picture for a tenth of it, and a tone as long
    root = o.folder / "compositions/flash"
    block(root, "clip", "Flash", FULL, "<canvas></canvas>", "flash.js")
    save(o.folder, "flash", "Flash and click", 1280, 720, 30, 10, [track("clip", "block", "clip", "Flash", 0, 10, 0), track("clicks", "audio", "clicks.wav", "Clicks", 0, 10, 1)])
    with wave.open(str(root / "assets/clicks.wav"), "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(48000)
        f.writeframes(b"".join(struct.pack("<h", int(20000 * math.sin(i * math.tau / 48)) if i % 48000 < 4800 else 0) for i in range(480000)))
    root = o.folder / "compositions/broken"
    (root / "blocks/clip").mkdir(parents=True)
    (root / "blocks/clip/index.html").write_text(PAGE.format(name="Broken", css=FULL, body="<canvas></canvas>"))
    (root / "blocks/clip/style.css").write_text("")
    (root / "blocks/clip/script.js").write_text("window.automedia.registerRenderer(() => { throw new Error('The sea is not defined'); });\n")
    save(o.folder, "broken", "Broken clip", 800, 600, 30, 3, [track("clip", "block", "clip", "Clip", 0, 3, 0)])
    for i in range(o.many):
        id = f"small-{i}"
        part = PARTS[i % 5][0]
        block(o.folder / "compositions" / id, "scene", part, FULL, "<canvas></canvas>", "scene.js", scene=SCENES[part])
        save(o.folder, id, f"{part} {i+1}", 640, 360, 30, 2 + i % 4, [track("scene", "block", "scene", part, 0, 2 + i % 4, 0)])
        ids.append(id)
    (o.folder / "compositions/.order.json").write_text(json.dumps(dict(ids=ids)))


main()
