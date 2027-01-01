"""The icon people see is the one in assets, pixel for pixel, never a picture somebody scaled:
  icons.py PACKAGES [OLD.AppImage]   what window/package made: the setup and all it installs, the AppImage and the menu after an install.
                                     With OLD, also the menu after an update in place from that version
  icons.py window                    on Windows, through on_windows.py: what a running window gives the title and the taskbar
Linux needs wrestool, 7z and GTK 4 for Python. Everything is installed in a home of its own."""
import os, shutil, struct, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
SIZES = (16, 24, 32, 48, 64, 128, 256, 512)
bad = []


def told(ok, what):
    print("ok    " if ok else "WRONG ", what)
    if not ok:
        bad.append(what)


def frames(ico):
    """Each picture in an .ico by its size, as it is stored."""
    count = struct.unpack_from("<H", ico, 4)[0]
    rows = [struct.unpack_from("<4B2H2I", ico, 6 + 16 * i) for i in range(count)]
    return {r[0] or 256: ico[r[7]:r[7] + r[6]] for r in rows}


def program(file, name):
    made = subprocess.run(["wrestool", "-x", "-t14", file], capture_output=True).stdout
    told(made and frames(made) == frames((ASSETS / "icon.ico").read_bytes()), f"{name}: " + (f"icons of {sorted(frames(made))}" if made else "no icon at all"))


def menu(data, when):
    """The pictures in the menu's folder, and whether a program that starts now finds them."""
    for size in SIZES:
        file = data / f"icons/hicolor/{size}x{size}/apps/automedia.png"
        told(file.exists() and file.read_bytes() == (ASSETS / f"icon/{size}.png").read_bytes(), f"{when}: the menu's icon of {size}")
    look = ("import gi, sys; gi.require_version('Gtk', '4.0'); from gi.repository import Gtk; t = Gtk.IconTheme.new(); "
            "t.set_search_path([sys.argv[1], '/usr/share/icons']); sys.exit(not t.has_icon('automedia'))")
    told(subprocess.run([sys.executable, "-c", look, data / "icons"], stderr=subprocess.DEVNULL).returncode == 0, f"{when}: the menu finds it")
    told("Icon=automedia\n" in (data / "applications/automedia.desktop").read_text(), f"{when}: the menu entry asks for it")


def packages(folder, old):
    image, setup = next(folder.glob("*.AppImage")), next(folder.glob("*.exe"))
    with tempfile.TemporaryDirectory(prefix="automedia-icons-") as tmp:
        tmp = Path(tmp)
        program(setup, "the setup")
        subprocess.run(["7z", "x", "-y", f"-o{tmp}/setup", setup], check=True, stdout=subprocess.DEVNULL)
        for name in ("window.exe", "automedia.exe"):
            # the engine under v… has the command's name too, but nobody sees that one
            found = [p for p in (tmp / "setup").rglob(name) if name == "window.exe" or p.parent == tmp / "setup"]
            told(found, f"{name} is in the setup")
            for p in found:
                program(p, str(p.relative_to(tmp / "setup")))
        new = tmp / "Automedia.AppImage"
        shutil.copyfile(image, new)
        new.chmod(0o755)
        subprocess.run([new, "--appimage-extract"], check=True, cwd=tmp, stdout=subprocess.DEVNULL)
        told((tmp / "squashfs-root/.DirIcon").read_bytes() in [p.read_bytes() for p in (ASSETS / "icon").glob("*.png")], "the AppImage's own icon")
        for when, first in [("installed", None), ("updated", old)]:
            if when == "updated" and not old:
                continue
            home = tmp / when
            data, app = home / ".local/share", home / "Automedia.AppImage"
            # as on a computer in use: another program has its icon in each of these folders already
            for size in SIZES:
                (data / f"icons/hicolor/{size}x{size}/apps").mkdir(parents=True)
                shutil.copy(ASSETS / f"icon/{size}.png", data / f"icons/hicolor/{size}x{size}/apps/another.png")
            shutil.copyfile("/usr/share/icons/hicolor/index.theme", data / "icons/hicolor/index.theme")
            # no screen for it: registering opens no window, and a slip here must not open one either
            env = {"PATH": os.environ["PATH"], "HOME": str(home), "XDG_DATA_HOME": str(data), "APPIMAGE_EXIT_AFTER_INSTALL": "true"}
            if first:
                shutil.copyfile(first, app)
                app.chmod(0o755)
                subprocess.run([app, "--integrate"], check=True, env=env, stdout=subprocess.DEVNULL)
            # most computers have this list of icons, and it isn't read again while the folder looks unchanged
            subprocess.run(["gtk-update-icon-cache", "-f", "-q", data / "icons/hicolor"], check=True)
            time.sleep(1.1)
            shutil.copy(new, app)
            # an update starts the new one as the old one was started, without --integrate
            subprocess.run([app] + ([] if first else ["--integrate"]), check=True, env=env, stdout=subprocess.DEVNULL)
            menu(data, when)


def window():
    import ctypes as C
    u, g = C.WinDLL("user32"), C.WinDLL("gdi32")
    for f in (u.SendMessageW, u.GetClassLongPtrW, u.LoadImageW, u.GetDC):
        f.restype = C.c_void_p
    library = tempfile.mkdtemp(prefix="automedia-icons-")
    started = subprocess.Popen([ROOT / "out/native/automedia-window.exe", "--library", library, "--port", "28765", "--mute"], creationflags=0x08000000)

    class Info(C.Structure):
        _fields_ = [("icon", C.c_int), ("x", C.c_uint), ("y", C.c_uint), ("mask", C.c_void_p), ("colour", C.c_void_p)]

    class Bitmap(C.Structure):
        _fields_ = [("type", C.c_long), ("w", C.c_long), ("h", C.c_long), ("row", C.c_long), ("planes", C.c_ushort), ("bits", C.c_ushort), ("at", C.c_void_p)]

    def pixels(icon):
        info, b = Info(), Bitmap()
        assert u.GetIconInfo(C.c_void_p(icon), C.byref(info))
        g.GetObjectW(C.c_void_p(info.colour), C.sizeof(b), C.byref(b))
        head = C.create_string_buffer(struct.pack("<IiiHHIIiiII", 40, b.w, -b.h, 1, 32, 0, 0, 0, 0, 0, 0), 1100)
        out = C.create_string_buffer(b.w * b.h * 4)
        assert g.GetDIBits(C.c_void_p(u.GetDC(None)), C.c_void_p(info.colour), 0, b.h, out, head, 0)
        return b.w, out.raw

    try:
        found, end = [], time.time() + 20
        each = C.WINFUNCTYPE(C.c_int, C.c_void_p, C.c_ssize_t)

        def one(h, _):
            owner = C.c_ulong()
            u.GetWindowThreadProcessId(C.c_void_p(h), C.byref(owner))
            if owner.value == started.pid and u.IsWindowVisible(C.c_void_p(h)):
                found.append(h)
            return True
        while not found and time.time() < end:
            u.EnumWindows(each(one), 0)
            time.sleep(0.2)
        assert found, "no window"
        for what, kind, of_class in (("the title's", 0, -34), ("the taskbar's", 1, -14)):
            icon, until = None, time.time() + 5     # it comes a moment after the window
            while not icon and time.time() < until:
                icon = u.SendMessageW(C.c_void_p(found[0]), 0x7F, kind, 0) or u.GetClassLongPtrW(C.c_void_p(found[0]), of_class)
                time.sleep(0.05)
            if not icon:
                told(False, what + " icon: none")
                continue
            size, shown = pixels(icon)
            pick = u.LoadImageW(None, str(ASSETS / "icon.ico"), 1, size, size, 0x10)
            told(pixels(pick) == (size, shown), f"{what} icon, of {size}")
    finally:
        started.kill()
        subprocess.run([ROOT / "out/native/automedia.exe", "stop", "--port", "28765", "--library", library], stdout=subprocess.DEVNULL, creationflags=0x08000000)
        shutil.rmtree(library, ignore_errors=True)


if sys.argv[1] == "window":
    window()
else:
    packages(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if sys.argv[2:] else None)
if bad:
    sys.exit(f"{len(bad)} wrong")
