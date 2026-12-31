"""The version before, held against the new one: python3 window/tests/before.py [PICTURES]
An agent changes the open film. While B is down the same frame stands there as it was; let go, it is the new one again."""
import os, sys, tempfile, time
from pathlib import Path

import job
from slips import ends

with tempfile.TemporaryDirectory(prefix="automedia-before-", dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as there:
    folder = Path(there)
    library, engine = job.started(folder)
    shots = Path(sys.argv[1]).resolve() if sys.argv[1:] else folder
    shots.mkdir(exist_ok=True)
    try:
        look = lambda name: f"shot {shots}/{name}.png"
        w = job.window(folder, library, "before", ["wait 300", look("old"), "key B", "see Nothing was changed since you opened it.", "let B", "wait 9000",
            look("new"), "key B", "wait 500", "see This is how it was before", look("held"), "let B", "wait 500", "gone This is how it was before", look("again"),
            # at another frame too
            "key End", "wait 400", "key B", "wait 500", "see This is how it was before", "let B"])
        job.until((shots / "old.png").exists)
        time.sleep(1)
        script = next((library / "compositions/loop/blocks").glob("*/script.js"))
        script.write_text("window.automedia.registerRenderer(() => { document.body.style.background = '#b02030'; });\n")
        ends(folder, w)
        old, new, held, again = ((shots / f"{n}.png").read_bytes() for n in ("old", "new", "held", "again"))
        assert old != new and held not in (new, again)
    finally:
        engine.terminate()
        engine.wait(10)
print("the version before: ok")
