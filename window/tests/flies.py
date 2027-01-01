"""A picture travels from the wall to the stage and home again: python3 window/tests/flies.py [PICTURES]
Filmed picture by picture. In the middle of the window it has to grow on the way there and shrink on the way back, and never be gone.
The first way back is from a picture that Automedia opened with: nobody came to it from the wall."""
import os, sys, tempfile
from pathlib import Path

import job
from slips import ends

GROUND = 48


def width(path):
    """How wide the picture is, in points, along a line through the middle of the stage."""
    lit = [x for x, point in enumerate(job.row_of(path, 250)) if max(point[:3]) > GROUND]
    return lit[-1] - lit[0] + 1 if lit else 0


with tempfile.TemporaryDirectory(prefix="automedia-flies-", dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as there:
    folder = Path(there)
    library, engine = job.started(folder)
    films = Path(sys.argv[1]).resolve() if sys.argv[1:] else folder
    (films / "there").mkdir(parents=True, exist_ok=True)
    (films / "home").mkdir(exist_ok=True)
    (films / "first").mkdir(exist_ok=True)
    try:
        w = job.window(folder, library, "flies", ["motion", "size 1280 800", "wait 2500", "click 145 20", f"film {films}/first 500", "wait 1500",
            "click 300 210", f"film {films}/there 600", "wait 900", "click 145 20", f"film {films}/home 500"])
        ends(folder, w)
        there, home, first = ([width(p) for p in sorted((films / n).glob("*.png"))] for n in ("there", "home", "first"))
        print("there", *there)
        print("home", *home)
        print("first", *first)
        full = there[-1]
        assert full > 800 and len({x for x in there if 0 < x < full}) >= 5, "it is just there"
        assert len({x for x in home if 0 < x < full}) >= 3, "it doesn’t travel home"
        assert len({x for x in first if 0 < x < full}) >= 3, "it doesn’t travel home when Automedia opened with it"
    finally:
        engine.terminate()
        engine.wait(10)
print("pictures travel: ok")
