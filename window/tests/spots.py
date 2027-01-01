"""What a person clicks is what the agent gets: a click on the film is saved at the spot under the mouse, and its picture has the ring there.
  python3 window/tests/spots.py [PICTURES]   with bars beside the film, above and below it, with and without the panel, looked at from near
On Linux also in a real window with a real mouse, at 100, 125 and 150 %. Every point of the film has a color of its own, redder to the
right and greener further down, on blue: a picture of the window says where the film stands and what is under the mouse."""
import json, os, struct, subprocess, sys, tempfile, time, zlib
from itertools import accumulate
from pathlib import Path

import job

ROOT = job.ROOT
PAGE = '<!doctype html><html><head><style>html,body{margin:0}canvas{display:block;width:100vw;height:100vh}</style></head><body><canvas></canvas><script type="module" src="script.js"></script></body></html>'
DRAWS = """const c = document.querySelector("canvas"), g = c.getContext("2d");
window.automedia.registerRenderer(() => {
  const w = c.width = innerWidth, h = c.height = innerHeight, all = (fill) => { g.fillStyle = fill; g.fillRect(0, 0, w, h); };
  const from = (x, y, to) => { const q = g.createLinearGradient(0, 0, x, y); q.addColorStop(0, "#000"); q.addColorStop(1, to); return q; };
  all("#00f"); g.globalCompositeOperation = "lighter"; all(from(w, 0, "rgb(200 0 0)")); all(from(0, h, "rgb(0 200 0)"));
});
"""
FILMS = dict(wide=(640, 360), tall=(360, 640))
# the film, the window, whether the panel is open, and where the bars must be
ROOMS = [("wide", 1280, 800, False, "sides"), ("wide", 1700, 700, False, "sides"), ("wide", 1280, 800, True, ""), ("wide", 700, 860, False, "above"), ("wide", 960, 900, True, "above"),
         ("tall", 1280, 800, False, "sides"), ("tall", 1280, 800, True, "sides"), ("tall", 700, 860, False, "sides")]
SPOTS = [(0.22, 0.31), (0.54, 0.62)]


def rows_of(path):
    """A picture, whoever wrote it: how many bytes a point has, and its rows."""
    data, at, body = Path(path).read_bytes(), 8, b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        if kind == b"IHDR":
            w, h, deep, color = struct.unpack(">IIBB", data[at + 8:at + 18])
        if kind == b"IDAT":
            body += data[at + 8:at + 8 + size]
        at += size + 12
    n = {2: 3, 6: 4}[color]
    assert deep == 8, "written another way than this reads"
    body, long, last, rows = zlib.decompress(body), w * n, bytes(w * n), []
    for y in range(h):
        how, row = body[y * (long + 1)], bytearray(body[y * (long + 1) + 1:(y + 1) * (long + 1)])
        if how == 1:
            for c in range(n):
                row[c::n] = bytes(x & 255 for x in accumulate(row[c::n]))
        elif how == 2:
            row = bytearray((a + b) & 255 for a, b in zip(row, last))
        elif how:
            for x in range(long):
                a, b, c = (row[x - n], last[x], last[x - n]) if x >= n else (0, last[x], 0)
                if how == 3:
                    row[x] = (row[x] + (a + b) // 2) & 255
                else:
                    p, q, r = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    row[x] = (row[x] + (a if p <= q and p <= r else b if q <= r else c)) & 255
        last = bytes(row)
        rows.append(last)
    return n, rows


def box(path, like):
    """Left, top, right and bottom of all that has a color like that."""
    n, rows = rows_of(path)
    found = []
    for y, row in enumerate(rows):
        xs = [x for x, rgb in enumerate(zip(row[0::n], row[1::n], row[2::n])) if like(*rgb)]
        if xs:
            found.append((xs[0], y, xs[-1] + 1))
    assert found, f"nothing of that color in {path}"
    return min(f[0] for f in found), found[0][1], max(f[2] for f in found), found[-1][1] + 1


film_like = lambda r, g, b: b > 215 and max(r, g) < 215 and b - max(r, g) > 25
yellow = lambda r, g, b: r > 200 and g > 170 and b < 90


def film_in(path, film):
    """Where the whole film stands in a picture of the window: the topmost of all that is blue. The time bar has pictures of it too."""
    n, rows = rows_of(path)
    at = lambda x, y: film_like(*rows[y][x * n:x * n + 3])
    t = next((y for y, row in enumerate(rows) if sum(at(x, y) for x in range(0, len(row) // n, 8)) > 10), None)
    assert t is not None, f"no film in {path}"
    l = next(x for x in range(len(rows[t]) // n) if at(x, t + 3))
    r = next((x for x in range(l, len(rows[t]) // n) if not at(x, t + 3)), len(rows[t]) // n)
    b = next(y for y in range(t, len(rows)) if not at((l + r) // 2, y))
    w, h = FILMS[film]
    assert abs((r - l) / (b - t) * h / w - 1) < 0.02, f"{path} doesn't show the whole film: {(l, t, r, b)}"
    return l, t, r, b


def under(path, x, y):
    """What is at this point of the window, as the film's colors say it."""
    n, rows = rows_of(path)
    r, g, b = rows[y][x * n:x * n + 3]
    assert film_like(r, g, b), f"{path} has no film at {x}, {y}"
    return r / 2, g / 2


def made():
    """The two films."""
    ids = {}
    for film, (w, h) in FILMS.items():
        id = ids[film] = job.api("createComposition", name=film.title())["id"]
        job.tool("update_settings", compositionId=id, width=w, height=h, kind="film" if film == "wide" else "image")      # an image has no time bar
        job.tool("create_block", compositionId=id)
        files = job.tool("list_files", compositionId=id)["files"]
        for name, text in (("index.html", PAGE), ("script.js", DRAWS)):
            path = next(f for f in files if f.startswith("blocks/") and f.endswith(name))
            job.tool("write_file", compositionId=id, path=path, encoding="utf8", content=text, expectedEtag=job.tool("read_file", compositionId=id, path=path)["etag"])
    return ids


def agrees(library, film, id, text, want, film_wide):
    """The mark that was saved, and the ring in the agent's picture, in percent. They may differ by a point of the window."""
    def there():
        return next((r for r in job.api("windowRemarks", compositionId=id)["remarks"] if r["text"] == text), None)
    marks = job.until(there)["marks"]
    if want is None:
        assert marks == [], f"{text}: beside the film it is about the whole of it, not {marks}"
        return
    assert marks, f"{text}: no spot was saved, the click was at {want}"
    at, slack = marks[0]["at"], 130 / film_wide * max(1, FILMS[film][0] / FILMS[film][1])
    assert all(abs(a - b) <= slack for a, b in zip(at, want)), f"{text}: clicked {want}, saved {at}"
    picture = library / "compositions" / id / ".remarks" / (there()["id"] + ".png")
    job.until(picture.exists)
    l, t, r, b = box(picture, yellow)
    n, rows = rows_of(picture)
    ring = (l + r) * 50 / (len(rows[0]) / n), (t + b) * 50 / len(rows)
    assert all(abs(a - b) <= slack + 0.5 for a, b in zip(ring, want)), f"{text}: clicked {want}, the ring is at {ring}"


def played(folder, library, name, id, steps):
    w = job.window(folder, library, name, steps, opened=id)
    assert w.wait(40) == 0, (folder / f"{name}.log").read_text()


def share(x, y, film):
    l, t, r, b = film
    return (x - l) * 100 / (r - l), (y - t) * 100 / (b - t)


def spots(folder, library, pictures, film):
    """By the steps of a script: where the film stands in every room, then a click at known places of it, near and far, and beside it."""
    id = made()[film]
    rooms = [(f"{film} {w}x{h}{' panel' if panel else ''}", w, h, panel, bars) for f, w, h, panel, bars in ROOMS if f == film]
    shape = lambda w, h, panel, was: ([f"size {w} {h}"] if w else []) + (["key D"] if panel != was else []) + ["wait 700"]
    steps, was = ["wait 2500"], False
    for name, w, h, panel, _ in rooms:
        steps += [*shape(w, h, panel, was), f"shot {pictures / name}.png"]
        was = panel
    played(folder, library, film + "-rooms", id, steps)
    want = []
    for i, (name, w, h, panel, bars) in enumerate(rooms):
        if i % 2 == 0:      # two rooms in one window: a hidden screen lasts half a minute
            steps, was = ["wait 2000"], False
        l, t, r, b = place = film_in(f"{pictures / name}.png", film)
        assert bars != "sides" or l > 20, f"{name} should have bars beside the film: {place}"
        assert bars != "above" or t > 60, f"{name} should have bars above the film: {place}"
        steps += shape(w, h, panel, was)
        was = panel
        for j, (across, down) in enumerate(SPOTS):
            # never twice at the same spot: there the click opens what was said
            x, y = round(l + (r - l) * (across + i * 0.03)), round(t + (b - t) * (down - i * 0.05))
            # the last one from near
            says = f"{name} {'near' if j else 'whole'}"
            near = [f"move {x} {y}", "wheel -240", "wheel -240", "wait 900", f"shot {pictures / says}.png"] if j else []
            steps += [*near, f"click {x} {y}", "wait 100", f"type {says}", "key Enter", "wait 500", *(["key F", "wait 500"] if near else [])]
            want.append((says, (x, y, place), r - l))
        if bars == "sides":
            for side, x in (("left", l // 2), ("right", r + l // 2)):
                steps += [f"click {x} {(t + b) // 2}", "wait 100", f"type {name} {side}", "key Enter", "wait 500"]
                want.append((f"{name} {side}", None, r - l))
        if i % 2 or i == len(rooms) - 1:
            played(folder, library, f"{film}-clicks{i // 2}", id, steps)
    for says, at, wide in want:
        if at:
            x, y, place = at
            at = share(x, y, place)
            if says.endswith("near"):
                now = under(pictures / f"{says}.png", x, y)
                # with little beside the film, what is under the mouse stays there while the wheel turns
                assert "1280x800" not in says or film != "wide" or abs(now[0] - at[0]) < 1.5 and abs(now[1] - at[1]) < 1.5, f"{says}: the wheel moved {at} away and put {now} there"
                at, wide = now, 130
        agrees(library, film, id, says, at, wide)


def real(folder, id, scale, wide, high, panel):
    """Inside kit/tools/hidden: the window on a screen of this scale, and the mouse of that screen."""
    act = lambda *steps: subprocess.run([ROOT / "build/inject", *map(str, steps)], check=True, timeout=20)
    screen = round(1840 / scale), round(980 / scale)
    subprocess.run(["kscreen-doctor", f"output.1.scale.{scale}"], check=True, timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = subprocess.Popen([ROOT / "window/start", "--open", id, "--wide", str(wide), "--high", str(high)], stderr=(folder / "real.log").open("w"))
    try:
        time.sleep(4)
        if panel:
            act("k32")      # D: the remarks
            time.sleep(1)
        seen = folder / "seen.png"
        subprocess.run([ROOT / "kit/tools/picture", seen, "0", "0", *map(str, screen)], check=True, timeout=15, stdout=subprocess.DEVNULL)
        l, t, r, b = film_in(seen, "wide")
        n, rows = rows_of(seen)
        q = len(rows[0]) / n / screen[0]
        want = []
        for j, (across, down) in enumerate(SPOTS):
            x, y = round((l + (r - l) * across) / q), round((t + (b - t) * down) / q)
            act(f"{x},{y}", "w200", "down", "up", "w300")
            act(*(("k24", "k49", "k18") if j == 0 else ("k20", "k17", "k24")), "w200", "k28", "w700")      # one, two, and Enter
            want.append(share(x * q, y * q, (l, t, r, b)))
        (folder / "want.json").write_text(json.dumps(dict(want=want, wide=(r - l) / q)))
        assert w.poll() is None, "the window is gone"
    finally:
        if w.poll() is None:
            w.terminate()
            w.wait()


REAL = [(1180, 620, False), (1180, 620, True), (640, 640, False)]


def mouse(folder, library, pictures, scale):
    """The same clicks by a real mouse, on a screen of this scale."""
    id = made()["wide"]
    os.environ.update(AUTOMEDIA_TEST_LIBRARY=str(library), AUTOMEDIA_TEST_PORT=str(job.PORT), KWIN_LOG=str(folder / "screen.log"))
    for wide, high, panel in REAL:
        name = f"wide {wide}x{high}{' panel' if panel else ''} at {scale}"
        there = pictures / name
        there.mkdir(exist_ok=True)
        subprocess.run([ROOT / "kit/tools/hidden", sys.executable, __file__, "real", there, id, scale, str(wide), str(high), str(int(panel))], check=True, timeout=45)
        facts = json.loads((there / "want.json").read_text())
        for says, want in zip(("one", "two"), facts["want"]):
            try:
                agrees(library, "wide", id, says, want, facts["wide"])
            except AssertionError as e:
                raise AssertionError(f"{name}: {e}") from None
        for r in job.api("windowRemarks", compositionId=id)["remarks"]:
            job.api("windowRemark", compositionId=id, act="delete", remark=r["id"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["real"]:
        _, _, there, id, scale, wide, high, panel = sys.argv
        real(Path(there), id, float(scale), int(wide), int(high), panel == "1")
        sys.exit()
    parts = [*FILMS, *(["1", "1.25", "1.5"] if sys.platform == "linux" else [])]
    chosen = [a for a in sys.argv[1:] if a in parts] or parts
    pictures = next((Path(a).resolve() for a in sys.argv[1:] if a not in parts), None)
    if len(chosen) > 1:      # each with an engine and a library of its own, two at a time
        if "1" in chosen and not (ROOT / "build/inject").exists():
            subprocess.run([ROOT / "kit/tools/input"], cwd=ROOT, check=True)
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(2) as two:
            sys.exit(max(two.map(lambda part: subprocess.run([sys.executable, __file__, part, *([str(pictures)] if pictures else [])]).returncode, chosen)))
    with tempfile.TemporaryDirectory(prefix="automedia-spots-", dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as there:
        pictures = pictures or Path(there) / "pictures"
        pictures.mkdir(parents=True, exist_ok=True)
        library, engine = job.started(Path(there))
        try:
            (spots if chosen[0] in FILMS else mouse)(Path(there), library, pictures, chosen[0])
        finally:
            engine.terminate()
            engine.wait(10)
    print(f"{chosen[0]}: ok")
