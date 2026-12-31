"""A file comes in with the mouse and by the system's own file box, in the real window on a hidden screen:
python3 window/tests/files.py [PICTURES]. The one who drags is another program, as in life."""
import os, shutil, subprocess, sys, tempfile, time, zlib, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INPUT = ROOT / "out/input"
FAKE = "https://raw.githubusercontent.com/KDE/plasma-wayland-protocols/81f22d75443d225e50d797f3888e2a6a3c308331/src/protocols/fake-input.xml"


def hand():
    """The program that moves the mouse and the keys of the hidden screen."""
    if (INPUT / "inject").exists():
        return
    INPUT.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-fsSL", FAKE, "-o", INPUT / "fake.xml"], check=True)
    for kind, name in (("client-header", "fake.h"), ("private-code", "fake.c")):
        subprocess.run(["wayland-scanner", kind, INPUT / "fake.xml", INPUT / name], check=True)
    subprocess.run(["clang", f"-I{INPUT}", ROOT / "window/tools/inject.c", INPUT / "fake.c", "-lwayland-client", "-lm", "-o", INPUT / "inject"], check=True)


def png(path, color):
    row = b"\0" + bytes(color) * 320
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 320, 180, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(row * 180)) + part(b"IEND", b""))


SOURCE = """
import sys, gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, Gio
def up(app):
    w = Gtk.ApplicationWindow(application=app, title="Export item", default_width=240, default_height=140)
    label = Gtk.Label(label="Drag me"); w.set_child(label); d = Gtk.DragSource(actions=Gdk.DragAction.COPY)
    d.connect("prepare", lambda *a: Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list([Gio.File.new_for_path(sys.argv[1])]))); label.add_controller(d); w.present()
a = Gtk.Application(application_id="test.export.item"); a.connect("activate", up); a.run([])
"""


def inside(folder):
    """On the hidden screen."""
    act = lambda *steps: subprocess.run([INPUT / "inject", *steps], check=True, timeout=20)
    window = subprocess.Popen([ROOT / "window/start", "--open", "loop"], stderr=(folder / "window.log").open("w"))
    source = None
    try:
        time.sleep(2.5)
        source = subprocess.Popen(["python3", "-c", SOURCE, folder / "Red #1 + café.png"], stderr=(folder / "source.log").open("w"))
        time.sleep(2)
        shot(folder, "before")
        act("180,220", "w200", "down", "w200", "190,225", "w50", "220,240", "w50", "400,300", "w50", "600,400", "w50", "800,450", "w50", "900,470", "w400")
        shot(folder, "over")
        act("up", "w1500")
        shot(folder, "dropped")
        source.terminate(); source.wait()
        # the system's file box: Ctrl I opens it, and the keyboard is in its line of words
        subprocess.run(["wl-copy", folder / "Blue.svg"], check=True)
        act("900,100", "w100", "ctrl1", "k23", "ctrl0", "w3500")
        shot(folder, "box")
        act("ctrl1", "k30", "k47", "ctrl0", "w300", "k28", "w2000")
        shot(folder, "chosen")
        # and once more, but it is left with Escape: nothing comes in and nothing is wrong
        act("ctrl1", "k23", "ctrl0", "w2500", "k1", "w600")
        shot(folder, "left")
        assert window.poll() is None, "the window is gone"
    finally:
        for p in (source, window):
            if p and p.poll() is None:
                p.terminate(); p.wait()


def shot(folder, name):
    subprocess.run([ROOT / "window/tools/picture", folder / f"{name}.png"], check=True, timeout=15, stdout=subprocess.DEVNULL)


if len(sys.argv) > 2 and sys.argv[1] == "inside":
    inside(Path(sys.argv[2])); sys.exit()
hand()
sys.path.insert(0, str(ROOT / "window/tests"))
sys.argv = sys.argv[:1] + sys.argv[1:2]
pictures = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
from job import PORT, api, started
with tempfile.TemporaryDirectory(prefix="automedia-files-") as tmp:
    folder = Path(tmp); png(folder / "Red #1 + café.png", (200, 40, 40)); (folder / "Blue.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180"><rect width="320" height="90" fill="#24c"/></svg>')
    library, engine = started(folder)
    try:
        had = len(api("windowOpen", compositionId="loop")["media"]["tracks"])
        env = dict(os.environ, AUTOMEDIA_TEST_LIBRARY=str(library), AUTOMEDIA_TEST_PORT=str(PORT), KWIN_LOG=str(folder / "screen.log"))
        r = subprocess.run([ROOT / "window/tools/hidden", sys.executable, __file__, "inside", folder], cwd=ROOT, env=env, timeout=60, capture_output=True, text=True)
        if pictures:
            pictures.mkdir(parents=True, exist_ok=True)
            for p in [*folder.glob("*.log"), *(folder / n for n in ("before.png", "over.png", "dropped.png", "box.png", "chosen.png", "left.png"))]:
                if p.exists(): shutil.copy(p, pictures)
        assert r.returncode == 0, r.stdout + r.stderr
        tracks = api("windowOpen", compositionId="loop")["media"]["tracks"]
        layers = [x.get("name", "") for x in tracks]
        assert len(layers) == had + 2 and layers[-2:] == ["Red #1 + café.png", "Blue.svg"], layers
        assert all(x["duration"] >= 1 and x["kind"] == "image" for x in tracks[-2:]), tracks
        print("files by mouse and by the system's box: ok", layers[-2:])
    finally:
        engine.terminate(); engine.wait()
