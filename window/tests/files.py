"""A file comes in with the mouse and by the system's own file box, in the real window on a hidden screen:
python3 window/tests/files.py [PICTURES]. The one who drags is another program, as in life. The two ways run at the same time,
each on a screen of its own. On Windows only the mouse has a test."""
import os, shutil, subprocess, sys, tempfile, time, zlib, struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def png(path, color):
    row = b"\0" + bytes(color) * 320
    part = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", struct.pack(">IIBBBBB", 320, 180, 8, 2, 0, 0, 0)) + part(b"IDAT", zlib.compress(row * 180)) + part(b"IEND", b""))


MANY = ("One.png", "Notes.txt", "Two.png")
SOURCE = """
import sys, gi
gi.require_version("Gtk", "4.0"); gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, Gio
def up(app):
    w = Gtk.ApplicationWindow(application=app, title="Export item", default_width=240, default_height=140)
    label = Gtk.Label(label="Drag me"); w.set_child(label); d = Gtk.DragSource(actions=Gdk.DragAction.COPY)
    d.connect("prepare", lambda *a: Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list([Gio.File.new_for_path(p) for p in sys.argv[1:]]))); label.add_controller(d); w.present()
a = Gtk.Application(application_id="test.export.item"); a.connect("activate", up); a.run([])
"""

# A screen nobody sees has no mouse on Windows: who asks there where it is, and over which window, gets no answer. So the program
# that drags answers that for itself, and says when the button goes up. All the rest is Windows' own way of dragging.
WINDOWS_SOURCE = r"""
param([int]$Window, [string]$Over, [string]$Dropped, [string]$Files)
Add-Type -ReferencedAssemblies System.Windows.Forms, System.Drawing @'
using System; using System.Collections.Specialized; using System.Drawing; using System.Runtime.InteropServices;
using System.Threading; using System.Windows.Forms;
public class Source : Form {
  delegate bool Each(IntPtr w, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(Each f, IntPtr l);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr w);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr w, out int pid);
  [DllImport("user32.dll")] static extern bool GetClientRect(IntPtr w, int[] r);
  [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr w, IntPtr after, int x, int y, int cx, int cy, uint how);
  [DllImport("user32.dll")] static extern bool PostMessage(IntPtr w, uint msg, IntPtr a, IntPtr b);
  [DllImport("user32.dll")] static extern bool PrintWindow(IntPtr w, IntPtr to, uint how);
  [DllImport("user32.dll")] static extern bool GetGUIThreadInfo(uint thread, IntPtr info);
  [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
  [DllImport("kernel32.dll", CharSet = CharSet.Ansi)] static extern IntPtr GetProcAddress(IntPtr from, string name);
  [DllImport("kernel32.dll")] static extern IntPtr GetModuleHandle(string name);
  [DllImport("kernel32.dll")] static extern bool VirtualProtect(IntPtr at, IntPtr size, uint how, out uint was);
  delegate int Where(IntPtr point);
  delegate IntPtr Under(long point);
  static Where where; static Under under;
  /// In this program alone, `name` is answered by `own`.
  static void Answer(string name, Delegate own) {
    IntPtr at = GetProcAddress(GetModuleHandle("user32.dll"), name); uint was;
    byte[] jump = { 0x48, 0xb8, 0, 0, 0, 0, 0, 0, 0, 0, 0xff, 0xe0 };
    BitConverter.GetBytes(Marshal.GetFunctionPointerForDelegate(own).ToInt64()).CopyTo(jump, 2);
    VirtualProtect(at, new IntPtr(12), 0x40, out was); Marshal.Copy(jump, 0, at, 12); VirtualProtect(at, new IntPtr(12), was, out was);
  }
  static IntPtr Holder(uint thread) {
    int size = 24 + 6 * IntPtr.Size; IntPtr p = Marshal.AllocHGlobal(size);
    Marshal.WriteInt32(p, size);
    IntPtr w = GetGUIThreadInfo(thread, p) ? Marshal.ReadIntPtr(p, 8 + 2 * IntPtr.Size) : IntPtr.Zero;
    Marshal.FreeHGlobal(p); return w;
  }
  static void Shot(IntPtr w, string path) {
    int[] r = new int[4]; GetClientRect(w, r);
    using (Bitmap b = new Bitmap(r[2], r[3])) {
      using (Graphics g = Graphics.FromImage(b)) { IntPtr d = g.GetHdc(); PrintWindow(w, d, 3); g.ReleaseHdc(d); }
      b.Save(path);
    }
  }
  public static void Drag(int pid, string over, string dropped, string[] files) {
    IntPtr window = IntPtr.Zero;
    for (int i = 0; i < 100 && window == IntPtr.Zero; i++) {
      Thread.Sleep(100);
      EnumWindows((w, l) => { int n; int[] r = new int[4]; GetWindowThreadProcessId(w, out n); GetClientRect(w, r);
        if (n == pid && IsWindowVisible(w) && r[2] >= 300) window = w; return true; }, IntPtr.Zero);
    }
    Rectangle all = SystemInformation.VirtualScreen;
    SetWindowPos(window, new IntPtr(-1), all.X, all.Y, all.Width, all.Height, 0x10);
    Thread.Sleep(2500);
    where = p => { Marshal.WriteInt32(p, all.X + 600); Marshal.WriteInt32(p, 4, all.Y + 400); return 1; }; under = p => window;
    Answer("GetCursorPos", where); Answer("WindowFromPoint", under);
    Source s = new Source { ShowInTaskbar = false, StartPosition = FormStartPosition.Manual, Location = new Point(-30000, -30000) };
    s.Shown += (a, b) => s.BeginInvoke((Action)(() => {
      uint thread = GetCurrentThreadId(); bool up = false;
      Thread hand = new Thread(() => {
        for (int i = 0; i < 400; i++) {
          PostMessage(Holder(thread), 0x200, new IntPtr(1), IntPtr.Zero); Thread.Sleep(20);
          if (i == 60) { Shot(window, over); up = true; }
        }
      });
      s.QueryContinueDrag += (c, q) => q.Action = up ? DragAction.Drop : DragAction.Continue;
      StringCollection l = new StringCollection(); l.AddRange(files); DataObject data = new DataObject(); data.SetFileDropList(l);
      hand.IsBackground = true; hand.Start();
      DragDropEffects took = s.DoDragDrop(data, DragDropEffects.Copy);
      Thread.Sleep(2500); Shot(window, dropped);
      Console.WriteLine("window " + window + ", took " + took); s.Close();
    }));
    Application.Run(s);
  }
}
'@
[Source]::Drag($Window, $Over, $Dropped, $Files.Split('|'))
"""


def on_windows(folder, library):
    from job import QUIET
    (folder / "drag.ps1").write_text(WINDOWS_SOURCE, encoding="utf-8-sig")
    w = subprocess.Popen([ROOT / "out/native/automedia-window.exe", "--library", library, "--port", str(PORT), "--mute", "--open", "loop"], stderr=(folder / "window.log").open("w"), **QUIET)
    try:
        for over, dropped, names in (("over", "dropped", ["Red #1 + café.png"]), ("over many", "many", MANY)):
            r = subprocess.run(["powershell", "-NoProfile", "-Sta", "-ExecutionPolicy", "Bypass", "-File", folder / "drag.ps1", "-Window", str(w.pid), "-Over", folder / f"{over}.png",
                                "-Dropped", folder / f"{dropped}.png", "-Files", "|".join(str(folder / n) for n in names)], capture_output=True, timeout=40, **QUIET)
            said = (r.stdout + r.stderr).decode(errors="replace")
            assert "took Copy" in said, said
        assert w.poll() is None, "the window is gone"
    finally:
        if w.poll() is None:
            w.terminate(); w.wait()


def inside(folder, how):
    """On the hidden screen."""
    act = lambda *steps: subprocess.run([ROOT / "build/inject", *steps], check=True, timeout=20)
    window = subprocess.Popen([ROOT / "window/start", "--open", "loop"], stderr=(folder / "window.log").open("w"))
    source = None
    try:
        time.sleep(2.5)
        if how == "mouse":
            source = subprocess.Popen(["python3", "-c", SOURCE, folder / "Red #1 + café.png"], stderr=(folder / "source.log").open("w"))
            time.sleep(2)
            shot(folder, "before")
            pull = ["180,220", "w200", "down", "w200", "190,225", "w50", "220,240", "w50", "400,300", "w50", "600,400", "w50", "800,450", "w50", "900,470", "w400"]
            act(*pull)
            shot(folder, "over")
            act("up", "w1500")
            shot(folder, "dropped")
            source.terminate(); source.wait()
            # three at once, and one of them is no picture
            source = subprocess.Popen(["python3", "-c", SOURCE, *(folder / n for n in MANY)], stderr=(folder / "source.log").open("a"))
            time.sleep(2)
            act(*pull)
            shot(folder, "over many")
            act("up", "w2500")
            shot(folder, "many")
            source.terminate(); source.wait()
        else:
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
    subprocess.run([ROOT / "kit/tools/picture", folder / f"{name}.png"], check=True, timeout=15, stdout=subprocess.DEVNULL)


if len(sys.argv) > 2 and sys.argv[1] == "inside":
    inside(Path(sys.argv[2]), sys.argv[3]); sys.exit()
if os.name != "nt" and not (ROOT / "build/inject").exists():
    subprocess.run([ROOT / "kit/tools/input"], cwd=ROOT, check=True)      # what moves the mouse and the keys of the hidden screen
sys.path.insert(0, str(ROOT / "window/tests"))
how = sys.argv[1] if sys.argv[1:] and sys.argv[1] in ("mouse", "box") else ""
pictures = Path(sys.argv[-1]).resolve() if len(sys.argv) > (2 if how else 1) else None
if not how:
    both = [subprocess.Popen([sys.executable, __file__, h, *sys.argv[1:]]) for h in ("mouse", "box")]
    sys.exit(max(p.wait(90) for p in both))
sys.argv = sys.argv[:1]
from job import PORT, api, started
with tempfile.TemporaryDirectory(prefix="automedia-files-") as tmp:
    folder = Path(tmp)
    for name, color in (("Red #1 + café.png", (200, 40, 40)), ("One.png", (40, 160, 60)), ("Two.png", (240, 180, 30))):
        png(folder / name, color)
    (folder / "Notes.txt").write_text("not a picture")
    (folder / "Blue.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="320" height="180"><rect width="320" height="90" fill="#24c"/></svg>')
    library, engine = started(folder)
    try:
        had = len(api("windowOpen", compositionId="loop")["media"]["tracks"])
        if os.name == "nt":
            assert how == "mouse", "on Windows only the mouse has a test"
            on_windows(folder, library)
        env = dict(os.environ, AUTOMEDIA_TEST_LIBRARY=str(library), AUTOMEDIA_TEST_PORT=str(PORT), KWIN_LOG=str(folder / "screen.log"))
        r = None if os.name == "nt" else subprocess.run([ROOT / "kit/tools/hidden", sys.executable, __file__, "inside", folder, how], cwd=ROOT, env=env, timeout=60, capture_output=True, text=True)
        if pictures:
            pictures.mkdir(parents=True, exist_ok=True)
            for f in [*(p for p in folder.glob("*.png") if p.name.islower() and " #" not in p.name), *folder.glob("*.log")]:
                shutil.copy(f, pictures / (f.name if f.suffix == ".png" else f"{how}-{f.name}"))
        assert r is None or r.returncode == 0, (r.returncode, r.stdout + r.stderr)
        tracks = api("windowOpen", compositionId="loop")["media"]["tracks"][had:]
        layers = [x.get("name", "") for x in tracks]
        assert layers == (["Red #1 + café.png", "One.png", "Two.png"] if how == "mouse" else ["Blue.svg"]), layers
        assert all(x["duration"] >= 1 and x["kind"] == "image" for x in tracks), tracks
        if how == "mouse":
            _, one, two = tracks
            assert one["lane"] == two["lane"] and abs(two["start"] - one["start"] - one["duration"]) < 0.01, (one, two)
        print("files", "by mouse, one and three together:" if how == "mouse" else "by the system's box:", "ok", layers)
    finally:
        engine.terminate(); engine.wait()
