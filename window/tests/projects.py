"""Projects, as a person uses them: python3 window/tests/projects.py [PICTURES]
They are sorted once by their names, carried, named, merged and taken apart, searched, and every step goes back."""
import json, sys, tempfile
from pathlib import Path

import job
from slips import play

NAMES = ["Garden · icon", "Garden · banner", "Garden · poster", "Lamp Oil · icon", "Lamp Oil · card", "A quiet thing"]


def homes():
    """What is in which project, by name. Those in none are left out."""
    l = job.api("windowLibrary")
    names = {p["id"]: p["name"] for p in l["projects"]}
    return {c["name"]: names[c["home"]] for c in l["compositions"] if c["home"] in names}


def of(**projects):
    return {name: project.replace("_", " ") for project, names in projects.items() for name in names}


def main(pictures):
    with tempfile.TemporaryDirectory() as f:
        folder = Path(f)
        library, engine = job.started(folder)
        try:
            for name in NAMES:
                job.api("createComposition", name=name)
            garden, oil, quiet = NAMES[:3], NAMES[3:5], NAMES[5:]
            n = 0

            def does(steps, now):
                """These steps, begun on the wall. Afterwards this is in which project."""
                nonlocal n
                n += 1
                play(folder, library, f"step{n}", ["key Backspace", "wait 700", *steps, "wait 400", f"shot {pictures}/{n}.png"])
                assert homes() == now, (n, homes())

            # the list has Lamp Oil at 210 and Garden at 240, and the quiet thing hangs first
            back, again = ["key Ctrl Z", "wait 500"], ["key Ctrl Shift Z", "wait 500"]
            now = of(Garden=garden, Lamp_Oil=oil)
            does(["see 5 compositions are in 2 projects now", *back, "see Undone: Sorted by their names", *again, "see Done again: Sorted by their names"], now)
            does(["move 310 200", "press", "move 250 205", "move 70 210", "wait 100", "release", "wait 300", "see Moved to Lamp Oil.", *back, "see Undone: Moved to", *again], now := now | of(Lamp_Oil=quiet))
            does(["right 70 240", "wait 200", "tap Rename", "wait 200", "key Ctrl A", "type Yard", "key Enter", "wait 300", "see “Garden” is “Yard” now."], now := of(Yard=garden, Lamp_Oil=oil + quiet))
            into = ["right 70 240", "wait 200", "tap Merge into…", "wait 200", "type lamp", "wait 100", "key Enter", "wait 200", "see Merge “Yard” into “Lamp Oil”?", "see All 3 compositions in “Yard” move", "tap Merge", "wait 400"]
            does([*into, "see “Yard” is part of “Lamp Oil” now.", *back, "see Undone: “Yard” is part of"], now)
            does([*into, *back, *again, "see Done again: “Yard” is part of", *back], now)
            does(["click 70 240", "wait 300", "click 1238 103", "wait 200", "tap Take apart", "wait 200", "see Take “Yard” apart?", "see Its 3 compositions go to No project.", "tap Take apart", "wait 400", "see “Yard” is taken apart.", *back, "see Undone:"], now)
            pick = ["click 190 66", "type quiet", "wait 200", "key Down", "key Ctrl A", "wait 100", "tap Move to project", "wait 200", "type Attic", "wait 100", "key Enter", "wait 500", "see Made “Attic”."]
            does([*pick, "key Escape", "wait 200", *back, "see Undone: Made “Attic”"], now)
            does(pick, now := now | of(Attic=quiet))
            # what is made in a project belongs to it
            does(["tap Attic", "wait 300", "tap New", "wait 500", "tap An empty one", "wait 1200"], now | {"New composition": "Attic"})
            # inside a project the next one is the next one there, and the way back leads there
            play(folder, library, "beside", ["key Backspace", "wait 700", "tap Yard", "wait 300", "click 310 200", "wait 1200", "see Garden · poster", "key Ctrl →", "wait 1200", "see Garden · banner", "key Ctrl →", "wait 1200",
                "see Garden · icon", "key Ctrl →", "wait 600", "see Garden · icon", "tap Yard", "wait 600", "see poster", "gone A quiet thing"])
            # what an agent answered waits for the person, wherever it belongs
            one = next(c["id"] for c in job.api("windowLibrary")["compositions"] if c["name"] == "Lamp Oil · card")
            job.api("windowRemark", compositionId=one, act="make", text="Brighter", view=dict(time=0), marks=[])
            r = job.tool("remark_wait", holder="ada", waitSeconds=5)["remark"]
            job.tool("remark_answer", remark=r["id"], holder="ada", text="It is brighter now.")
            play(folder, library, "waits", ["key Backspace", "wait 700", f"shot {pictures}/waits.png", "tap Waiting for you", "wait 400", f"shot {pictures}/waiting.png", "gone A quiet thing", "see card", "key Escape", "wait 300", "see A quiet thing"])
            # one comes back to where one was: from a project, a search, a composition, and the next day
            for i in range(60):
                job.api("createComposition", name=f"{i:02} of many")
            here, top = ["wait 400", "gone 59 of many", "see 10 of many"], ["wait 400", "see 59 of many"]
            play(folder, library, "far", ["key Backspace", "wait 900", "move 700 500", "wheel -9000", *top, "wheel 1300", *here, f"shot {pictures}/far.png", "tap Lamp Oil", "wait 400", "see card", "key Escape", *here,
                "click 190 66", "type of many", *top, "key Escape", "key Escape", *here, "click 700 500", "wait 1500", "key Backspace", *here, f"shot {pictures}/far-again.png"])
            play(folder, library, "next day", ["key Backspace", *here, f"shot {pictures}/next-day.png"])
        finally:
            engine.kill()
    print("projects: ok")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
        main(Path(sys.argv[1]).resolve())
    else:
        with tempfile.TemporaryDirectory() as d:
            main(Path(d))
