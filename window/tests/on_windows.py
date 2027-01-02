"""The tests of the window on Windows, on a desktop nobody sees:
  pythonw on_windows.py TEST...      such as projects, or slips:words
They run three at a time, in the order given. `heavy`, `flies` and what measures belong in a run of their own.
It needs a session with a screen: from ssh, start it as an interactive scheduled task. Beside this folder it wants what the tests
want on Linux: out/native with the programs, kit/tools and window/tests. What it did is in said.txt, pictures in pictures/TEST."""
import ctypes as C, glob, os, runpy, subprocess, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def inside(asked):
    test, _, case = asked.partition(":")
    pictures = ROOT / "pictures" / test
    pictures.mkdir(parents=True, exist_ok=True)
    began, sys.argv = time.time(), [test + ".py", case or str(pictures)]
    try:
        try:
            runpy.run_path(str(ROOT / "window/tests" / (test + ".py")), run_name="__main__")
        except SystemExit as e:      # a test that ends with 0 is fine
            if e.code:
                raise
        print(f"{asked}: {time.time() - began:.0f} s")
    except BaseException:
        print(asked, "FAILED")
        traceback.print_exc()


def one(asked):
    """A test in a process of its own, and all it said."""
    p = subprocess.run([sys.executable, __file__, "one", asked], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=0x08000000)
    return p.stdout.decode("utf-8", "replace")


def hidden(asked):
    """This program once more, on a desktop of its own, by what the kit's hidden.py has for it."""
    sys.argv = ["hidden.py", str(ROOT / "hidden.txt")]
    space = {}
    exec((ROOT / "kit/tools/windows/hidden.py").read_text(encoding="utf-8").split("\ndef main")[0], space)
    u, k = space["u"], space["k"]
    name = f"automedia-{os.getpid()}"
    desk = u.CreateDesktopW(name, None, None, 0, 0x10000000, None)
    assert desk, "no desktop"
    s, p = space["Start"](), space["Made"]()
    s.cb, s.desk = C.sizeof(s), name
    line = f'"{sys.executable}" "{__file__}" inside {" ".join(asked)}'
    assert k.CreateProcessW(None, C.create_unicode_buffer(line), None, None, False, 0x08000000, None, None, C.byref(s), C.byref(p))
    k.WaitForSingleObject(C.c_void_p(p.process), 900000)
    k.TerminateProcess(C.c_void_p(p.process), 1)
    u.CloseDesktop(C.c_void_p(desk))
    (ROOT / "ended").write_text("x")


if sys.argv[1] == "one":
    sys.path.insert(0, str(ROOT / "window/tests"))
    inside(sys.argv[2])
elif sys.argv[1] == "inside":
    sys.stdout = sys.stderr = (ROOT / "said.txt").open("w", buffering=1, encoding="utf-8")
    shell = [x for x in glob.glob(os.path.expanduser(r"~\AppData\Local\ms-playwright\chromium_headless_shell-*\*\*.exe")) if "headless" in x]
    os.environ.update(AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH=shell[0], TEMP=str(ROOT / "tmp"), TMP=str(ROOT / "tmp"), PYTHONUTF8="1")
    (ROOT / "tmp").mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as three:
        for said in three.map(one, sys.argv[2:]):
            print(said, end="")
else:
    hidden(sys.argv[1:])
