"""What must not go wrong when a person slips: python3 window/tests/slips.py [CASE...]
The cases run at the same time, each with a window on a hidden screen, an engine and a library of its own."""
import contextlib, json, os, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path

import job

APART = 1.5     # seconds in which the engine must have noticed a file that was changed


def ends(folder, w):
    code = w.wait(40)
    assert code == 0, (code, [l for f in folder.glob("*.log") for l in f.read_text(errors="replace").splitlines() if l.startswith(("Step", "waited"))])


def play(folder, library, name, steps, opened="loop"):
    ends(folder, job.window(folder, library, name, steps, opened=opened))


def remarks(id="loop"):
    return job.api("windowRemarks", compositionId=id)


def words(folder, library):
    """Escape, the wall and another composition keep the words that were begun, with their moment."""
    play(folder, library, "words", ["key S", "type Make it warmer", "key Escape", "see Your words are kept.", "gone Make it warmer", "see Go on writing",
        "key Backspace", "wait 300", "key Backspace", "wait 300", "see Go on writing",
        "key Ctrl →", "wait 1500", "see Say what to change", "key S", "type A new sky", "key Ctrl ←", "see A new sky", "key Escape", "key Ctrl ←", "wait 1500", "see Go on writing",
        "tap Go on writing", "see Make it warmer", "type , please", "key Enter", "see Sent.", "see Say what to change",
        "key Ctrl →", "wait 1500", "see Go on writing", "key S", "see A new sky", "key Ctrl A", "key Delete", "key Escape", "see Say what to change"])
    assert [r["text"] for r in remarks()["remarks"]] == ["Make it warmer, please"], remarks()


def crash(folder, library):
    """Words about two compositions are there again after the window was killed, and nothing was sent."""
    w = job.window(folder, library, "crash", ["key S", "type Make it warmer", "key Escape", "key Ctrl →", "wait 1500", "key S", "type A new sky", "wait 9000"])
    kept = library / "window.json"

    def both():
        return kept.exists() and all(x in kept.read_text() for x in ("Make it warmer", "A new sky"))
    job.until(both)
    mine = job.windows(folder / "crash.txt")
    assert mine
    for p in mine:
        os.kill(p, 9)
    w.wait(20)
    now = json.loads(kept.read_text())["open"]
    play(folder, library, "after", ["see A new sky", "key Escape", "key Ctrl ←", "wait 1500", "see Go on writing", "tap Go on writing", "see Make it warmer"], opened=now)
    assert all(not remarks(c["id"])["remarks"] for c in job.api("listCompositions"))


def disk(folder, library):
    """Words that can't be written are not called saved: the window says so, and that goes once they are."""
    kept = library / "window.json"
    kept.mkdir()
    (kept / "in the way").touch()
    w = job.window(folder, library, "disk", ["key S", "type Make it warmer", "wait 6500", "see Your words are still here", "tap Try saving again", "wait 600", "see Your words are still here",
        "shot " + str(folder / "said.png"), "wait 9000", "wait 4000", "gone Your words are still here", "see Make it warmer", "close"])
    job.until(lambda: (folder / "said.png").exists() or w.poll() is not None, 40)
    assert w.poll() is None, (folder / "disk.log").read_text()
    (kept / "in the way").unlink()
    kept.rmdir()
    ends(folder, w)
    assert "Make it warmer" in kept.read_text()


def closing(folder, library):
    """Closing the window doesn't throw away words that can't be written. It says so once, and stays."""
    kept = library / "window.json"
    kept.mkdir()
    (kept / "in the way").touch()
    ends(folder, job.window(folder, library, "closing", ["key S", "type Make it warmer", "close", "wait 300", "see Closing now loses them", "see Make it warmer",
        "shot " + str(folder / "held.png"), "tap Close anyway", "wait 300", "see it is closed by now"]))


def once(folder, library):
    """Enter begins the export. Pressing twice makes one file, and a film that is called an image loses its time until that is undone."""
    play(folder, library, "once", ["key Ctrl E", "wait 300", "see Make the MP4", "key Enter", "see Starting", "tap Starting", "key Enter", "wait 9000", "see sea-loop.mp4", "see Show it",
        "key Escape", "see 3 s", "right 640 300", "tap What it is", "wait 300", "tap It is an image", "wait 600", "gone 3 s", "see It is an image now.", "tap Undo", "wait 600", "see 3 s"])
    assert [f["fileName"] for f in job.api("listExports", compositionId="loop")] == ["sea-loop.mp4"]
    assert job.api("getComposition", compositionId="loop")["kindGuessed"]


def tips(folder, library):
    """A menu that Escape closes lets go of the mouse: what is pointed at next says what it does, without a click first."""
    values = ["move 47 590", "wait 1500", "see Name, size, length"]
    menu = "move 142 21" if sys.platform == "darwin" else "move 58 21"      # a Mac's own buttons come first
    play(folder, library, "tips", [menu, "press", "wait 120", "release", "wait 300", "see File", "key Escape", "wait 300", "gone File", *values,
        "move 640 300", "wait 300", "press right", "wait 120", "release right", "wait 300", "see What it is", "key Escape", "wait 300", "gone What it is", *values])


def late(folder, library):
    """An agent answers after the library came in and before the engine has the window among its listeners. The person sees it all the same."""
    said = job.api("windowRemark", compositionId="poster", act="make", text="Brighter", view=dict(time=0), marks=[])["remark"]["id"]
    door = socket.create_server(("127.0.0.1", 0))
    answered = threading.Event()

    def pour(a, b):
        try:
            while some := a.recv(65536):
                b.sendall(some)
        except OSError:
            pass
        for s in (a, b):
            with contextlib.suppress(OSError):
                s.shutdown(socket.SHUT_RDWR)

    def guest(a):
        first = a.recv(65536)
        if first.startswith(b"GET /events"):
            answered.wait(30)
        b = socket.create_connection(("127.0.0.1", job.PORT))
        b.sendall(first)
        threading.Thread(target=pour, args=(b, a), daemon=True).start()
        pour(a, b)

    def doorman():
        while True:
            try:
                threading.Thread(target=guest, args=(door.accept()[0],), daemon=True).start()
            except OSError:
                return
    threading.Thread(target=doorman, daemon=True).start()
    w = job.window(folder, library, "late", ["wait 1000", f"shot {folder}/begun.png", "wait 7000", "see Your agent answered"], port=door.getsockname()[1])
    job.until((folder / "begun.png").exists)
    job.tool("remark_answer", remark=said, holder="ada", text="It is brighter now.")
    time.sleep(2 * APART)        # the engine has told everyone who listened
    answered.set()
    ends(folder, w)
    door.close()


def yes(folder, library):
    """A yes is for what is seen, as it is now."""
    job.api("windowRemark", compositionId="loop", act="make", text="Make it red", view=dict(time=0), marks=[dict(n=1, at=[30, 30])])
    w = job.window(folder, library, "yes", ["key D", "wait 300", "click 1060 93", "wait 100", "see Answer", "key Ctrl Enter", "see A remark is open.", "gone Approved", "key Escape",
        "key S", "type Redder", "key Ctrl Enter", "see Your remark is still open.", "gone Approved", "see Redder", "key Escape", "key Ctrl Enter", "see Approved.", "wait 300", "gone Go on answering",
        "key Ctrl Z", "wait 300", "see No longer approved.", "key Ctrl Shift Z", "wait 300", "see Approved", "wait 7000", "gone Approved", "see Approve"])

    def approved():
        return remarks()["approved"]
    try:
        job.until(approved)
    except AssertionError:
        ends(folder, w)
        raise
    job.until(lambda: not approved())
    assert remarks()["remarks"][0]["state"] == "waiting", "what the approval closed is open again"
    job.until(approved)
    time.sleep(1)
    script = library / "compositions/loop/blocks/scene/script.js"
    script.write_text(script.read_text() + "\n// by somebody's own editor\n")
    ends(folder, w)
    assert not approved()


def drag(folder, library):
    """One undo takes back all of a drag, and a drag that was given up leaves Redo as it was."""
    media = library / "compositions/paper-boat/media.json"
    about = library / "compositions/paper-boat/composition.json"
    facts = lambda: (json.loads(media.read_text()), {k: v for k, v in json.loads(about.read_text()).items() if k != "updatedAt"})
    was = facts()
    pull = ["click 800 710", "wait 100", "move 702 710", "press", "move 740 710", "wait 50", "move 790 710"]
    play(folder, library, "pulled", [*pull, "release", "wait 400", "see ” is "], opened="paper-boat")
    pulled = facts()
    assert pulled != was, "the drag did nothing"
    job.api("windowEdit", compositionId="paper-boat", say="back", changes=[dict(kind="track", id=b["id"], **{"from": a, "to": b}) for a, b in zip(pulled[0]["tracks"], was[0]["tracks"]) if a != b])
    assert facts() == was
    # where a part begins: the film's ground is cut there, and goes back with it
    cut = ["move 1180 598", "press", "move 1150 598", "wait 50", "move 1100 598", "release", "wait 400", "see begins at"]
    play(folder, library, "part", cut, opened="paper-boat")
    assert facts() != was
    now = facts()
    job.api("windowEdit", compositionId="paper-boat", say="back", changes=[dict(kind=k, id=y["id"], **{"from": y, "to": x}) for k, l in (("track", "tracks"), ("marker", "markers")) for x, y in zip(was[0][l], now[0][l]) if x != y])
    assert facts() == was
    play(folder, library, "part", [*cut, "key Ctrl Z", "wait 400", "see Undone"], opened="paper-boat")
    assert facts() == was, "Undo left something of the drag"
    play(folder, library, "drag", [*pull, "release", "wait 400", "key Ctrl Z", "wait 400", "see Undone",
        "key Ctrl Shift Z", "wait 400", "key Ctrl Z", "wait 400", *pull, "key Escape", "release", "wait 300", "key Ctrl Shift Z", "wait 400", "see Done again"], opened="paper-boat")
    assert facts() == pulled


def holding(folder, library):
    """Someone else changes the film while the mouse holds a part of it. That is there once the mouse lets go, and so is what was pulled."""
    media = library / "compositions/paper-boat/media.json"
    was = media.read_text()
    w = job.window(folder, library, "holding", ["move 1180 598", "press", "move 1150 598", "shot " + str(folder / "down.png"), "move 1100 598", "wait 3000", "gone Another name",
        "move 1090 598", "release", "wait 400", "see begins at", "see Another name"], opened="paper-boat")
    job.until(lambda: (folder / "down.png").exists() or w.poll() is not None, 40)
    job.api("updateSettings", compositionId="paper-boat", name="Another name")
    ends(folder, w)
    assert media.read_text() != was, "what was pulled is lost"


def many(folder, library):
    """Undo of three that were deleted says so when one didn't come back."""
    w = job.window(folder, library, "many", ["key Backspace", "wait 400", "key Ctrl A", "key Delete", "wait 600", "see 7 compositions are deleted.", "wait 8000", "key Ctrl Z", "wait 3000", "see 6 of 7 are undone. Someone changed the rest since."])

    def gone():
        return not job.api("listCompositions")
    job.until(gone)
    job.api("windowPutBack", compositionId="poster", index=0)
    ends(folder, w)
    assert len(job.api("listCompositions")) == 7


CASES = dict(words=words, crash=crash, disk=disk, closing=closing, once=once, yes=yes, drag=drag, holding=holding, many=many, tips=tips, late=late)

if __name__ == "__main__":
    names = sys.argv[1:] or list(CASES)
    if len(names) > 1:
        runs = {n: subprocess.Popen([sys.executable, __file__, n]) for n in names}
        sys.exit(max([p.wait() for p in runs.values()]))
    with tempfile.TemporaryDirectory(prefix="automedia-slips-", dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as there:
        library, engine = job.started(Path(there))
        try:
            CASES[names[0]](Path(there), library)
        finally:
            engine.terminate()
            engine.wait(10)
    print(names[0] + ": ok")
