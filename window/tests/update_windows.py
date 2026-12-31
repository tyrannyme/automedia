"""window/tests/update.py for Windows, on a desktop nobody sees:
  pythonw update_windows.py FOLDER old|next
FOLDER holds update.py, hidden.py from kit/tools/windows, a `library`, and what window/package made: for `old`, 0.8.0's own setup beside the folder
`new`; for `next`, the trials in `first` and `new`. It needs a session with a screen: from ssh, start it as an interactive
scheduled task. What it did is in FOLDER/said.txt. 0.8.0 is really installed, and removed again, so nothing of Automedia may
be installed on that PC. The trials keep to FOLDER."""
import ctypes as C, functools, glob, http.server, json, os, shutil, subprocess, sys, threading, time, traceback, winreg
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


def inside(how):
    sys.path.insert(0, str(HERE))
    import update
    from update import PORT, Page, health, kept, until
    space = parts()
    import ctypes.wintypes
    library = HERE / "library"
    had, path, real = kept(library), path_now(), real_one()
    os.environ.update(AUTOMEDIA_LIBRARY=str(library), AUTOMEDIA_LOOPBACK_PORT=str(PORT), AUTOMEDIA_CDP_PORT=str(PORT + 1), APPDATA=str(HERE / "appdata"), AUTO_TEST_ROOT=str(HERE / "lab"))
    os.environ["AUTOMEDIA_NODE"] = glob.glob(os.path.expanduser(r"~\scoop\apps\nodejs-lts\2*\node.exe"))[-1]
    os.environ["AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH"] = next(x for x in glob.glob(os.path.expanduser(r"~\AppData\Local\ms-playwright\chromium_headless_shell-*\*\*.exe")) if "headless" in x)
    if how == "old":
        assert not list(PROGRAMS.glob("[Aa]utomedia*")), "Automedia is installed here"
        serve(HERE / "new")
        t = time.time()
        subprocess.run([next(HERE.glob("*0.8.0*.exe")), "/S"], check=True, timeout=90, **QUIET)
        old = PROGRAMS / "automedia"
        until(lambda: (old / "Automedia.exe").exists() or (old / "automedia.exe").exists())
        print(f"0.8.0 installed in {time.time() - t:.0f} s")
        (old / "resources/app-update.yml").write_text("provider: generic\nurl: http://127.0.0.1:39750/\nupdaterCacheDirName: automedia-updater\n")
        app = subprocess.Popen([next(old.glob("[Aa]utomedia.exe")), f"--user-data-dir={library}"], **QUIET)
        page = Page(PORT + 1)
        assert health()["version"] == "0.8.0"
        state = lambda: page.run("window.studio?.updates.get()") or dict(status="")
        version = until(lambda: (s := state())["status"] == "available" and s)["version"]
        page.run("window.studio.updates.download()")
        until(lambda: state()["status"] == "ready", 40)
        t = time.time()
        page.run("setTimeout(() => window.studio.updates.install(), 200), 1")
        app.wait(60)                     # Windows looks through the setup before it lets it start
        print(f"0.8.0 closed after {time.time() - t:.1f} s")
        root, command = PROGRAMS / "automedia-native", "automedia"
    else:
        facts = json.loads((HERE / "new/latest.yml").read_text())
        at = HERE / "served/feed/latest/download"
        shutil.copytree(HERE / "new", at, dirs_exist_ok=True)
        shutil.copytree(HERE / "new", HERE / f"served/feed/download/v{facts['version']}", dirs_exist_ok=True)
        serve(HERE / "served")
        subprocess.run([next((HERE / "first").glob("*.exe")), "/S"], check=True, timeout=60, **QUIET)
        root, command = HERE / "lab/native", "trialmedia"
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
        time.sleep(3)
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
    print("beside it:", sorted(p.name for p in root.iterdir()))
    if how == "old":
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
    left = lambda: [str(p) for p in ([*PROGRAMS.glob("[Aa]utomedia*")] if how == "old" else [*root.rglob("*")])]
    end = time.time() + 15
    while left() and time.time() < end:
        time.sleep(0.2)
    assert not left(), left()[:9]
    print("nothing is left after removing it")
    assert path_now() == path, "PATH is another one"
    now = kept(library)
    assert now == had, [k for k in now.keys() | had.keys() if now.get(k) != had.get(k)][:9]
    assert real_one() == real, "the real library was touched"
    print(f"the library is as it was: {len(had)} files. PATH and the PC's own library too")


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
