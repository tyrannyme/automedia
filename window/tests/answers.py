"""What agents answered, and where it leads: python3 window/tests/answers.py [PICTURES]
Several answers lead to all of them, Escape leads back to the search, and what is put aside comes back with a new answer."""
import json, os, sys, tempfile, time
from pathlib import Path

import job
from slips import ends, play

ASKED = ["poster", "badge", "flash"]

with tempfile.TemporaryDirectory(prefix="automedia-answers-", dir=os.environ.get("AUTOMEDIA_TEST_ROOM")) as there:
    folder = Path(there)
    library, engine = job.started(folder)
    shots = Path(sys.argv[1]).resolve() if sys.argv[1:] else folder
    shots.mkdir(exist_ok=True)
    look = lambda name: f"shot {shots}/{name}.png"

    def answers(remark, text):
        job.tool("remark_answer", remark=remark, holder="ada", text=text)
    try:
        said = {id: job.api("windowRemark", compositionId=id, act="make", text="Brighter", view=dict(time=0), marks=[])["remark"]["id"] for id in ASKED}
        w = job.window(folder, library, "all", ["key Backspace", "wait 700", "click 190 66", "type boat", "wait 300", "see The paper boat", "gone Harbour poster", look("begun"), f"shot {folder}/begun.png", "wait 6000",
            "see 3 answers", look("news"), "tap Show", "wait 500", "see Harbour poster", "see Ahoy badge", "see Flash and click", "gone The paper boat", look("all"), "gone 3 answers",
            "key Escape", "wait 300", "see The paper boat", "gone Harbour poster", "key Escape", "wait 300", "see Waiting for you",
            # one is put aside: no yes, only out of the way
            "right 700 200", "wait 200", look("menu"), "tap Later", "wait 400", "see Put aside until there is a new answer.", look("aside"), "key Ctrl Z", "wait 400", "see Undone: Put aside until", "key Ctrl Shift Z", "wait 400"])
        job.until((folder / "begun.png").exists)
        since = time.time()
        for id in ASKED:
            answers(said[id], "It is brighter now.")
        print(f"answered in {time.time() - since:.1f} s", flush=True)
        ends(folder, w)
        kept = json.loads((library / "window.json").read_text())["later"]
        assert len(kept) == 1, kept
        (id, l), = kept.items()
        assert l == [f"{said[id]} 1"], kept
        assert not any(c["approved"] for c in job.api("windowLibrary")["compositions"])
        name = dict(poster="Harbour poster", badge="Ahoy badge", flash="Flash and click")[id]
        play(folder, library, "next", ["key Backspace", "wait 700", "tap Waiting for you", "wait 300", f"gone {name}", look("next")])
        job.api("windowRemark", compositionId=id, act="write back", remark=said[id], text="A little more")
        answers(said[id], "Brighter still.")
        play(folder, library, "again", ["key Backspace", "wait 700", "tap Waiting for you", "wait 300", f"see {name}"])
    finally:
        engine.terminate()
        engine.wait(10)
print("answers: ok")
