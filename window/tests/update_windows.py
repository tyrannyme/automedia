"""window/tests/update.py for Windows, on a desktop nobody sees:
  pythonw update_windows.py FOLDER public|closed|open|next
FOLDER holds update.py, hidden.py from kit/tools/windows, a `library`, and in `first` and `new`:
  public        a published setup in `first`. It updates itself to what GitHub offers now
  closed, open  0.8.0's setup in `first`, and in `new` the one that a person opens by hand, with 0.8.0 closed or still open. 0.8.0 can't find updates
  next          the trials that window/package made
With new/launcher.exe, which 7z takes out of the new setup, the installed launcher has to be that one afterwards.
It needs a session with a screen: from ssh, start it as an interactive scheduled task. What it did is in FOLDER/said.txt. All but the
trials are really installed, and removed again, so nothing of Automedia may be installed on that PC. Nothing here tells a program where
to look for updates."""
import ctypes as C, functools, glob, http.server, json, os, shutil, subprocess, sys, threading, time, traceback, urllib.request, winreg
from pathlib import Path

HERE = Path(sys.argv[1]).resolve()
QUIET = dict(creationflags=0x08000000)
PROGRAMS = Path(os.environ["LOCALAPPDATA"]) / "Programs"


def parts():
    """The hands and the eyes of hidden.py, without its own run."""
    keep, sys.argv = sys.argv, ["hidden.py", str(HERE / "hidden.txt")]
    space = {}
    exec((HERE / "hidden.py").read_text(encoding="utf-8").split("\ndef main")[0], space)
    sys.argv = keep
    return space


def path_now():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
        return winreg.QueryValueEx(k, "Path")


REAL = Path(os.environ["APPDATA"]) / "Automedia"      # before a run gets a folder of its own


def real_one():
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for p in REAL.rglob("*") if p.is_file()}


def serve(folder):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    threading.Thread(target=http.server.ThreadingHTTPServer(("127.0.0.1", 39750), functools.partial(Quiet, directory=folder)).serve_forever, daemon=True).start()


def talks(command, port, library):
    """The installed command, with pipes, as an agent has it."""
    p = subprocess.Popen([command, "mcp", "--port", str(port), "--library", library], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **QUIET)
    try:
        for i, (method, params) in enumerate([("initialize", dict(protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="t", version="1"))), ("tools/call", dict(name="list_compositions", arguments={}))]):
            p.stdin.write(json.dumps(dict(jsonrpc="2.0", id=i, method=method, params=params)).encode() + b"\n")
            p.stdin.flush()
            r = json.loads(p.stdout.readline())
            assert "result" in r and not r["result"].get("isError"), r
        p.stdin.close()
        assert p.wait(10) == 0
    finally:
        p.poll() is None and p.kill()


def window_of(space, name):
    """The big window of the program `name`, whoever started it."""
    found = []
    u, k = space["u"], space["k"]
    k.OpenProcess.restype = C.c_void_p

    def look(h, _):
        n = C.wintypes.DWORD()
        u.GetWindowThreadProcessId(h, C.byref(n))
        p = k.OpenProcess(0x1000, False, n.value)
        b, size = C.create_unicode_buffer(999), C.wintypes.DWORD(999)
        k.QueryFullProcessImageNameW(C.c_void_p(p), 0, b, C.byref(size))
        k.CloseHandle(C.c_void_p(p))
        if b.value.lower().endswith(name) and u.IsWindowVisible(h) and space["rects"](h)[1][2] >= 300:
            found.append((h, b.value))
        return True
    u.EnumWindows(C.WINFUNCTYPE(C.c_int, C.c_void_p, C.c_ssize_t)(look), 0)
    return found[0] if found else None


def holds(pid, what):
    """Whether the running program has these bytes in its memory."""
    k = C.WinDLL("kernel32", use_last_error=True)
    class Info(C.Structure):
        _fields_ = [("base", C.c_void_p), ("first", C.c_void_p), ("p0", C.c_uint32), ("part", C.c_uint32), ("size", C.c_size_t), ("state", C.c_uint32), ("protect", C.c_uint32), ("type", C.c_uint32)]
    k.OpenProcess.restype = C.c_void_p
    h = C.c_void_p(k.OpenProcess(0x410, False, pid))
    at, i, got = 0, Info(), C.c_size_t()
    k.VirtualQueryEx.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t]
    k.ReadProcessMemory.argtypes = [C.c_void_p, C.c_void_p, C.c_void_p, C.c_size_t, C.c_void_p]
    try:
        while k.VirtualQueryEx(h, at, C.byref(i), C.sizeof(i)):
            if i.state == 0x1000 and i.protect in (2, 4, 8) and i.size < 200_000_000:
                b = C.create_string_buffer(i.size)
                if k.ReadProcessMemory(h, at, b, i.size, C.byref(got)) and what in b.raw[:got.value]:
                    return True
            at = (i.base or 0) + i.size
    finally:
        k.CloseHandle(h)
    return False


def inside(how):
    sys.path.insert(0, str(HERE))
    import update
    from update import PORT, health, kept, until
    space = parts()
    import ctypes.wintypes
    library = HERE / "library"
    had, path, real = kept(library), path_now(), real_one()
    os.environ.update(AUTOMEDIA_LIBRARY=str(library), AUTOMEDIA_LOOPBACK_PORT=str(PORT), AUTOMEDIA_CDP_PORT=str(PORT + 1), APPDATA=str(HERE / "appdata"), AUTO_TEST_ROOT=str(HERE / "lab"))
    os.environ["AUTOMEDIA_NODE"] = glob.glob(os.path.expanduser(r"~\scoop\apps\nodejs-lts\2*\node.exe"))[-1]
    os.environ["AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH"] = next(x for x in glob.glob(os.path.expanduser(r"~\AppData\Local\ms-playwright\chromium_headless_shell-*\*\*.exe")) if "headless" in x)
    installs = how != "next"
    if installs:
        assert not list(PROGRAMS.glob("[Aa]utomedia*")), "Automedia is installed here"
    if how in ("closed", "open"):
        t = time.time()
        subprocess.run([next((HERE / "first").glob("*.exe")), "/S"], check=True, timeout=90, **QUIET)
        old = PROGRAMS / "automedia"
        print(f"0.8.0 installed in {time.time() - t:.0f} s")
        app = subprocess.Popen([next(old.glob("[Aa]utomedia.exe")), f"--user-data-dir={library}"], **QUIET)
        until(health, 60)      # right after it was installed Windows looks through all of it
        until(lambda: window_of(space, "automedia.exe"), 60)
        time.sleep(5)
        if how == "closed":
            space["u"].PostMessageW(window_of(space, "automedia.exe")[0], 0x10, 0, 0)
            app.wait(30)
        setup = next((HERE / "new").glob("*Setup.exe"))
        version, t = setup.name.split("-")[1], time.time()
        subprocess.run([setup], check=True, timeout=90)      # as a person opens it: with no arguments
        print(f"the setup took {time.time() - t:.0f} s, and 0.8.0 is", "still open" if app.poll() is None else "closed")
        time.sleep(3)
        if not health():
            print("nothing opened by itself")
            subprocess.Popen([PROGRAMS / "automedia-native/automedia.exe"], **QUIET)
        t = time.time()
        root, command = PROGRAMS / "automedia-native", "automedia"
    else:
        facts = dict(version=update.offered("latest.yml")) if how == "public" else json.loads((HERE / "new/latest.yml").read_text())
        root, command = (PROGRAMS / "automedia-native", "automedia") if how == "public" else (HERE / "lab/native", "trialmedia")
        if how == "next":
            at = HERE / "served/feed/latest/download"
            shutil.copytree(HERE / "new", at, dirs_exist_ok=True)
            shutil.copytree(HERE / "new", HERE / f"served/feed/download/v{facts['version']}", dirs_exist_ok=True)
            serve(HERE / "served")
        subprocess.run([next((HERE / "first").glob("*.exe")), "/S"], check=True, timeout=60, **QUIET)
        subprocess.Popen([root / f"{command}.exe", "--library", library, "--port", str(PORT)], **QUIET)
        w, _ = until(lambda: window_of(space, "window.exe"))
        first = until(health)["version"]
        time.sleep(4)
        space["shot"](w, str(HERE / "1-offered.bmp"))
        space["u"].AttachThreadInput(space["k"].GetCurrentThreadId(), space["u"].GetWindowThreadProcessId(w, None), True)

        def press(*names):
            for n in names:
                space["key"](w, n, True)
                space["key"](w, n, False)
        space["key"](w, "ctrl", True)
        press("k")
        space["key"](w, "ctrl", False)
        time.sleep(0.5)
        press(*"update")
        time.sleep(0.4)
        press("enter")
        time.sleep(0.8)
        space["shot"](w, str(HERE / "2-asks.bmp"))
        press("enter")
        time.sleep(15 if how == "public" else 3)      # it comes over the network
        space["shot"](w, str(HERE / "3-here.bmp"))
        t = time.time()
        press("enter")
        version = facts["version"]
        assert version != first
    until(lambda: (h := health()) and h["version"] == version and h["library"] == str(library), 60)
    w, its = until(lambda: window_of(space, "window.exe"))
    print(f"{version} is open {time.time() - t:.1f} s after the restart:", its.replace(str(PROGRAMS), "").replace(str(HERE), ""))
    time.sleep(3)
    space["shot"](w, str(HERE / f"4-{how}.bmp"))
    if installs:
        # it looked, and GitHub answered: what it offers has a sum that only the answer has
        answer = json.load(urllib.request.urlopen("https://github.com/tyrannyme/automedia/releases/latest/download/latest.yml", timeout=15))
        if answer["version"] == version:
            n = C.wintypes.DWORD()
            space["u"].GetWindowThreadProcessId(w, C.byref(n))
            until(lambda: holds(n.value, answer["sha512"].encode()), 25)
            print("GitHub's answer is in the window's memory")
    print("beside it:", sorted(p.name for p in root.iterdir()))
    packed, right = HERE / "new/launcher.exe", True
    if packed.exists():
        right = (root / (command + ".exe")).read_bytes() == packed.read_bytes()
        print("the launcher is the new setup's own:", right)
    if how in ("closed", "open"):
        print("of the old one there is left:", [str(p.relative_to(PROGRAMS)) for p in (PROGRAMS / "automedia").rglob("*")][:9])
    for ending in (".exe", ".com"):
        t = time.time()
        said = subprocess.run([root / (command + ending), "status", "--port", str(PORT)], capture_output=True, text=True, timeout=15, stdin=subprocess.DEVNULL, **QUIET)
        assert json.loads(said.stdout)["version"] == version, said
        print(f"{command}{ending} answers in {time.time() - t:.2f} s")
        talks(root / (command + ending), PORT, library)
    # the window goes, and Automedia with it
    space["u"].PostMessageW(w, 0x10, 0, 0)
    until(lambda: not window_of(space, "window.exe"))
    t = time.time()
    until(lambda: "window.exe" not in subprocess.run(["tasklist", "/fi", "imagename eq window.exe", "/nh"], capture_output=True, text=True, **QUIET).stdout, 60)
    print(f"its program ended {time.time() - t:.1f} s after the window")
    print(subprocess.run([root / f"{command}.com", "stop", "--port", str(PORT)], capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL, **QUIET).stdout.strip())
    subprocess.run([next(root.glob("Uninstall*.exe")), "/S"], timeout=60, **QUIET)
    until(lambda: not (root / f"{command}.exe").exists(), 30)
    left = lambda: [str(p) for p in ([*PROGRAMS.glob("[Aa]utomedia*")] if installs else [*root.rglob("*")])]
    end = time.time() + 15
    while left() and time.time() < end:
        time.sleep(0.2)
    assert not left(), left()[:9]
    print("nothing is left after removing it")
    split = lambda v: [x for x in v[0].split(";") if x]
    print("PATH: gone", [x for x in split(path) if x not in split(path_now())], "new", [x for x in split(path_now()) if x not in split(path)], "same kind", path[1] == path_now()[1])
    now = kept(library)
    assert now == had, [k for k in now.keys() | had.keys() if now.get(k) != had.get(k)][:9]
    assert real_one() == real, "the real library was touched"
    assert path_now() == path, "PATH is another one"
    print(f"the library is as it was: {len(had)} files. PATH and the PC's own library too")
    assert right, "an old launcher stayed"


def hidden():
    """This program once more, on a desktop of its own."""
    space = parts()
    u, k = space["u"], space["k"]
    name = f"automedia-{os.getpid()}"
    desk = u.CreateDesktopW(name, None, None, 0, 0x10000000, None)
    assert desk, "no desktop"
    s, p = space["Start"](), space["Made"]()
    s.cb, s.desk = C.sizeof(s), name
    line = f'"{sys.executable}" "{__file__}" "{HERE}" {sys.argv[2]} inside'
    assert k.CreateProcessW(None, C.create_unicode_buffer(line), None, None, False, QUIET["creationflags"], None, None, C.byref(s), C.byref(p))
    k.WaitForSingleObject(C.c_void_p(p.process), 170000)
    k.TerminateProcess(C.c_void_p(p.process), 1)
    u.CloseDesktop(C.c_void_p(desk))
    (HERE / "ended").write_text("x")


if len(sys.argv) > 3:
    sys.stdout = sys.stderr = (HERE / "said.txt").open("w", buffering=1, encoding="utf-8")
    try:
        inside(sys.argv[2])
        print("ok")
    except BaseException:
        traceback.print_exc()
else:
    hidden()
