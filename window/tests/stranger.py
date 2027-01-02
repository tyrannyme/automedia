"""What somebody new met on their first day with the window: python3 window/tests/stranger.py [PICTURES]
An MP4 of something see-through gets black behind it, or the colour chosen right there; a film stays a film, and its strip fills.
The keys that edit words stay with the words, a click picks a whole number, and what is out of reach is refused in words."""
import sys, tempfile, time
from pathlib import Path
from job import api, started, until, window

STILL = "window.automedia.registerRenderer(() => { document.body.textContent = 'not yet'; document.body.style.font = '60px sans-serif' });"


def run(folder, pictures):
    library, engine = started(folder)
    shot = lambda n: f"shot {pictures / n}.png"
    try:
        # See-through: the picture is said about where MP4 is chosen, and the file is made.
        id = api("createComposition", name="A title for the market, see-through", kind="film")["id"]
        api("updateSettings", compositionId=id, width=640, height=360, fps=12, durationSeconds=1)
        api("createBlock", compositionId=id, name="Words")
        w = window(folder, library, "clear", ["wait 1500", "key Ctrl E", "wait 300", shot("1-webm-first"), "click 1100 120", "wait 300", shot("1-mp4"),
            "key Enter", "wait 2500", shot("1-made")], opened=id)
        assert w.wait(40) == 0, (folder / "clear.log").read_text()
        made = api("listExports", compositionId=id)
        assert [m["format"] for m in made] == ["mp4"], made
        w = window(folder, library, "badge", ["wait 1500", *["key Right"] * 30, "key Ctrl E", "wait 300", "click 1100 120", "wait 300", shot("1-black"), "click 1116 143", "wait 600", shot("1-picker"), "click 1190 143", "key Ctrl A", "type ffd91a", "key Enter", "wait 300", shot("1-yellow")], opened="badge")
        assert w.wait(40) == 0, (folder / "badge.log").read_text()
        # The words of a remark, edited as people do it: nothing else hears the keys.
        about = lambda: {k: v for k, v in api("getComposition", compositionId="loop").items() if k in ("width", "height", "fps", "background")}
        w = window(folder, library, "words", ["wait 800", "click 560 300", "type one two three", "key Ctrl Left", "key Ctrl Left", "type X", "key Ctrl Shift Left", "type Y", "key End",
            "key Ctrl Backspace", "type four", "key Home", "type a", "key Ctrl End", "type !", "key Enter", "wait 800"])
        assert w.wait(30) == 0, (folder / "words.log").read_text()
        assert [r["text"] for r in api("windowOpen", compositionId="loop")["remarks"]] == ["aone Ytwo four!"]
        # A click picks the whole number, and what is out of reach changes nothing. A typed colour is one step to take back.
        w = window(folder, library, "size", ["wait 800", "key V", "wait 400", "click 1150 145", "type 640", "key Enter", "wait 400", "click 1150 145", "type 600720", "key Enter", "wait 400", shot("3-too-large")])
        assert w.wait(30) == 0 and about() == {"width": 640, "height": 720, "fps": 30, "background": "#101014"}, about()
        w = window(folder, library, "color", ["wait 800", "key V", "wait 400", "click 1190 223", "key Ctrl A", "type 226622", "key Enter", "wait 500", shot("5-color")])
        assert w.wait(30) == 0 and about()["background"] == "#226622", about()
        steps = [a for a in api("getActivity", compositionId="loop") if a["operation"] == "change_by_hand"]
        assert len(steps) == 2, steps
        # Nothing moves in it yet, but it has a length.
        for given in ({"kind": "film"}, {}):
            id = api("createComposition", name="A draft", **given)["id"]
            asset = api("createBlock", compositionId=id, name="Words")["asset"]
            path = dict(compositionId=id, path=f"blocks/{asset}/script.js")
            api("writeFile", **path, encoding="utf8", content=STILL, expectedEtag=api("readFile", **path)["etag"])
            api("updateSettings", compositionId=id, durationSeconds=3 if given else 2)
            w = window(folder, library, "draft", ["wait 5000", shot("4-draft-" + given.get("kind", "unsaid"))], opened=id)
            assert w.wait(40) == 0, (folder / "draft.log").read_text()
            assert api("getComposition", compositionId=id)["kind"] == "film", given
    finally:
        engine.terminate(); engine.wait(10)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="automedia-stranger-") as there:
        pictures = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(there) / "pictures"
        pictures.mkdir(parents=True, exist_ok=True)
        run(Path(there), pictures)
    print("a stranger's first day in the window: ok")
