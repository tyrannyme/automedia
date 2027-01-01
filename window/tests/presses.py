"""Menus near the foot of the window come up under the mouse. The click that opened one picks nothing in it; a pull to another row does.
  python3 window/tests/presses.py [PICTURES]   by the steps of a script, and by presses and releases that come from outside, in a real window"""
import os, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "window/tests"))

LAYER, TILE, CHOICE = (800, 717), (600, 776), (1183, 599)      # each where a row that does something comes up under it
# name, what is open, which button, how long it is held, and where it goes before it is let go; then the words of the menu, and whether it picks
CASES = [
    ("layer", "flash", "right", 80, [], False),
    ("layer held", "flash", "right", 2500, [], False),
    ("layer aside", "flash", "right", 40, [(807, 717)], False),
    ("layer from the edge", "flash", "right", 40, [(799.9, 717), (806.9, 717)], False),      # the menu begins at a whole point, a hair beside the mouse
    ("layer over the line", "flash", "right", 40, [(800, 729), (800, 720)], False),
    ("layer pulled", "flash", "right", 400, [(820, 700), (840, 685)], True),
    ("tile", "", "right", 80, [], False),
    ("tile aside", "", "right", 40, [(607, 776)], False),
    ("choice", "loop", "left", 300, [], False),
    ("choice pulled", "loop", "left", 400, [(1183, 640), (1183, 670)], True),
]
PLACE = {"flash": LAYER, "": TILE, "loop": CHOICE}
WORDS = {"flash": "Delete it and close the gap", "": "Delete the composition", "loop": "Choice 9"}


def path_of(case):
    """Where it goes down, and where it goes from there."""
    name, opened, _, _, way, _ = case
    return (way[0], way[1:]) if "line" in name or "edge" in name else (PLACE[opened], way)


def real(folder, name):
    """Inside kit/tools/hidden: one case with the mouse of the hidden screen."""
    case = next(c for c in CASES if c[0] == name)
    _, opened, button, hold, _, picks = case
    act = lambda *steps: subprocess.run([ROOT / "build/inject", *map(str, steps)], check=True, timeout=20)
    picture = lambda what: subprocess.run([ROOT / "kit/tools/picture", folder / f"{name}{what}.png"], check=True, timeout=15, stdout=subprocess.DEVNULL)
    # the window is 1280 by 800, in the middle of a screen of 1840 by 980
    at = lambda p: f"{round(p[0]) + 280},{round(p[1]) + 90}"
    down, way = path_of(case)
    w = subprocess.Popen([ROOT / "window/start", *(["--open", opened] if opened else [])], stderr=(folder / f"{name}.log").open("w"))
    try:
        time.sleep(3.5)
        if opened == "loop":
            act(at((47, 578)), "w200", "down", "up", "w700")
        # all in one go, with glides for the time between: every other step of `inject` takes 55 ms of its own, and a quick click is over by then
        r = "r" if button == "right" else ""
        act(at(down), "w400", "--batch", r + "down", f"glide{at(down)}/{hold}", *(f"glide{at(p)}/40" for p in way), r + "up")
        time.sleep(0.7)
        picture("")
        assert w.poll() is None, "the window is gone"
    finally:
        if w.poll() is None:
            w.terminate(); w.wait()


def real_on_windows(folder, library, pictures, case):
    """The same on Windows, where a desktop nobody sees has no mouse: the window gets the messages that Windows sends for one."""
    from job import QUIET, until
    name, opened, button, hold, _, _ = case
    keep, sys.argv = sys.argv, ["hidden.py", str(folder / "hidden.txt")]
    kit = {}
    exec((ROOT / "kit/tools/windows/hidden.py").read_text(encoding="utf-8").split("\ndef main")[0], kit)
    sys.argv = keep
    kit["log"].close()
    kit["say"] = lambda *a: None
    C, P, W, u, rects = (kit[x] for x in ("C", "P", "W", "u", "rects"))
    u.SetThreadDpiAwarenessContext.argtypes, u.GetDpiForWindow.argtypes = [P], [P]
    u.SetThreadDpiAwarenessContext(P(-4))
    w = subprocess.Popen([ROOT / "out/native/automedia-window.exe", "--library", library, "--port", os.environ["AUTOMEDIA_TEST_PORT"], "--mute", *(["--open", opened] if opened else [])],
                         stdout=subprocess.DEVNULL, stderr=(folder / f"{name}.log").open("w"), **QUIET)
    try:
        found = []

        def look(h, _):
            n = W.DWORD()
            u.GetWindowThreadProcessId(h, C.byref(n))
            if n.value == w.pid and u.IsWindowVisible(h) and rects(h)[1][2] >= 300:
                found.append(h)
            return True
        each = C.WINFUNCTYPE(W.BOOL, P, C.c_ssize_t)(look)

        def its_window():
            u.EnumWindows(each, 0)
            return found
        until(its_window)
        h = found[0]
        time.sleep(1.5)      # first it takes a size of its own
        scale = u.GetDpiForWindow(h) / 96
        for _ in range(2):      # its frame may take some of it
            (_, _, aw, ah), (_, _, cw, ch) = rects(h)
            u.SetWindowPos(h, None, 0, 0, aw - cw + round(1280 * scale), ah - ch + round(800 * scale), 0x416)      # also where the screen is smaller than that
            time.sleep(0.3)
        assert rects(h)[1][2:] == (round(1280 * scale), round(800 * scale)), rects(h)
        time.sleep(1.5)

        def send(message, held, p):
            assert u.PostMessageW(h, message, held, round(p[1] * scale) << 16 | round(p[0] * scale))
        if opened == "loop":
            for message, held in ((0x200, 0), (0x201, 1), (0x202, 0)):
                send(message, held, (47, 578))
                time.sleep(0.1)
            time.sleep(0.7)
        down, up, held = (0x204, 0x205, 2) if button == "right" else (0x201, 0x202, 1)
        at, way = path_of(case)
        send(0x200, 0, at)
        time.sleep(0.4)
        send(down, held, at)
        time.sleep(hold / 1000)
        for at in way:
            send(0x200, held, at)
            time.sleep(0.04)
        send(up, 0, at)
        time.sleep(0.7)
        kit["shot"](h, str(pictures / f"{name}.bmp"))
        assert w.poll() is None, "the window is gone"
    finally:
        if w.poll() is None:
            w.terminate()
            w.wait()


def presses(folder, pictures, place, mouse):
    import job
    from job import api, tool, started, window, PORT
    os.environ.update(AUTOMEDIA_TEST_PORT=str(PORT))
    library, engine = started(folder)
    try:
        # a wall that goes on under the foot of the window, and a choice low in the panel
        for i in range(30):
            api("createComposition", name=f"Small {i + 1}")
        for i in range(20):
            tool("put_control", compositionId="loop", control=dict(id=f"switch{i}", type="toggle", label=f"Switch {i + 1}", value=False))
        tool("put_control", compositionId="loop", control=dict(id="choice", type="select", label="Choice", value="1", options=[dict(value=str(i), label=f"Choice {i}") for i in range(1, 11)]))
        now = lambda: dict(flash=[t["id"] for t in api("getMedia", compositionId="flash")["tracks"]], wall=len(api("listCompositions")),
                           loop=next(c["value"] for c in tool("list_controls", compositionId="loop")["controls"] if c["id"] == "choice"))
        os.environ["AUTOMEDIA_TEST_LIBRARY"] = str(library)
        for case in (c for c in CASES if c[1] == place):      # the one that picks is the last of each
            name, opened, button, hold, _, picks = case
            before = now()
            if mouse and os.name == "nt":
                real_on_windows(folder, library, pictures, case)
            elif mouse:
                subprocess.run([ROOT / "kit/tools/hidden", sys.executable, __file__, "real", pictures, name], check=True, timeout=45, env=dict(os.environ, KWIN_LOG=str(folder / "screen.log")))
            else:
                down, way = path_of(case)
                steps = ["wait 900"] + (["key Backspace", "wait 900"] if not opened else []) + (["click 47 578", "wait 400"] if opened == "loop" else [])
                steps += [f"move {down[0]} {down[1]}", "wait 100", f"press {button}", f"wait {hold}"]
                for x, y in way:
                    steps += [f"move {x} {y}", "wait 30"]
                steps += [f"release {button}", "wait 500", f"shot {pictures / name} steps.png", ("gone " if picks else "see ") + WORDS[opened], "wait 300"]
                w = window(folder, library, name, steps, opened=opened or "loop")
                assert w.wait(40) == 0, (folder / (name + ".log")).read_text()
            after = now()
            assert (after != before) == picks, f"{name}, {'by mouse' if mouse else 'by steps'}: {before} became {after}"
    finally:
        engine.terminate()
        engine.wait(10)


if __name__ == "__main__":
    if sys.argv[1:2] == ["real"]:
        real(Path(sys.argv[2]), sys.argv[3])
        sys.exit()
    if sys.argv[1:2] == ["one"]:      # one place, one way
        _, _, place, how, pictures = sys.argv
        with tempfile.TemporaryDirectory(prefix="automedia-presses-") as there:
            presses(Path(there), Path(pictures), place, how == "mouse")
        sys.exit()
    if sys.platform == "linux" and not (ROOT / "build/inject").exists():
        subprocess.run([ROOT / "kit/tools/input"], cwd=ROOT, check=True)      # what moves the mouse of the hidden screen
    with tempfile.TemporaryDirectory(prefix="automedia-presses-") as there, ThreadPoolExecutor(3) as three:
        pictures = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(there)
        pictures.mkdir(parents=True, exist_ok=True)
        one = lambda a: subprocess.run([sys.executable, __file__, "one", *a, pictures], stdin=subprocess.DEVNULL).returncode
        both = [(p, h) for h in (("steps",) if sys.platform == "darwin" else ("steps", "mouse")) for p in PLACE]
        failed = [a for a, r in zip(both, three.map(one, both)) if r]
    if failed:
        sys.exit(f"failed: {failed}")
    print("presses: ok")
