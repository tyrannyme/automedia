"""Projects as the person changes them: python3 command/tests/projects.py ENGINE"""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    book = Path(folder, "shared", "projects.json")
    os.environ["AUTO_PROJECTS_FILE"] = str(book)

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    def api(op, fails=False, **given):
        r = urllib.request.Request(f"http://127.0.0.1:{port}/api/{op}", json.dumps(given).encode(), {"content-type": "application/json"})
        try:
            got = json.load(urllib.request.urlopen(r, timeout=20))
        except urllib.error.HTTPError as e:
            got = json.load(e)
        assert got["ok"] != fails, (op, given, got)
        return got if fails else got["data"]

    def start():
        p = subprocess.Popen([sys.argv[1], "daemon", "--library", folder, "--port", str(port)], stderr=subprocess.DEVNULL)
        for _ in range(100):
            try:
                api("listCompositions")
                return p
            except OSError:
                time.sleep(.04)
        raise AssertionError("no engine")

    def homes():
        l = api("windowLibrary")
        names = {p["id"]: p["name"] for p in l["projects"]}
        return {c["name"]: names.get(c["home"], "") for c in l["compositions"]}

    def project(name):
        return next(p["id"] for p in api("windowLibrary")["projects"] if p["name"] == name)

    def back(step, fails=False):
        turned = {k: [dict(id=t["id"], **{"from": t["to"], "to": t["from"]}) for t in v] if k in ("homes", "apart") else v for k, v in step.items()}
        return api("windowProjects", fails, act="turn", step=turned)

    engine = start()
    try:
        ids = {}
        for name in ("Lamp · icon", "Lamp • banner", "Harbour · map", "Harbour · boats", "Alone", "Odd one"):
            ids[name] = api("createComposition", name=name, kind="film")["id"]
        kept = Path(folder, "compositions", ids["Alone"], "composition.json").read_bytes()
        assert not any(homes().values()) and not api("windowLibrary")["sorted"]

        # what somebody placed before the first sorting stays, no project too
        api("windowProjects", act="move", ids=[ids["Lamp • banner"]], project="")
        sorting = api("windowProjects", act="sort")
        first = homes()
        assert first == {"Lamp · icon": "", "Lamp • banner": "", "Harbour · map": "Harbour", "Harbour · boats": "Harbour", "Alone": "", "Odd one": ""}, first
        undone = back(sorting["step"])
        assert undone["left"] == 0 and not any(homes().values()) and not json.loads(book.read_text())["projects"], "a name is left over"
        api("windowProjects", act="sort")
        assert not any(homes().values()), "it sorted a second time"
        back(undone["step"])
        assert homes() == first, "done again"

        # a new project out of two, renamed, and one of them moved on
        made = api("windowProjects", act="new", name="Lamp", ids=[ids["Lamp · icon"], ids["Alone"]])
        assert homes()["Alone"] == "Lamp" and made["project"] == project("Lamp")
        assert "already" in json.dumps(api("windowProjects", fails=True, act="new", name=" lamp ", ids=[]))
        api("windowProjects", fails=True, act="new", name="No project", ids=[])
        api("windowProjects", act="rename", project=project("Lamp"), name="Light")
        assert homes()["Alone"] == "Light"

        # what the person did an agent can't undo by itself
        assert "person" in json.dumps(api("setProject", fails=True, compositionIds=[ids["Alone"]], project="Harbour"))
        some = api("setProject", compositionIds=[ids["Alone"], ids["Odd one"]], project="Harbour")
        assert some["moved"] == 1 and some["left"] == [ids["Alone"]]
        api("renameProject", fails=True, project="Light", name="Dark")
        api("setProject", compositionIds=[ids["Alone"]], project="Harbour", asked=True)
        assert homes()["Alone"] == "Harbour"
        api("setProject", compositionIds=[ids["Alone"]], project="Light", asked=True)

        # merge and take apart, each taken back whole; what changed meanwhile stays as somebody made it
        before = homes()
        merged = api("windowProjects", act="merge", project=project("Harbour"), into=project("Light"))
        assert set(homes().values()) == {"Light", ""} and merged["project"] == project("Light")
        assert back(merged["step"])["left"] == 0 and homes() == before
        # another tool renames one: whoever listens hears of it, and an undo that would lose that isn't done
        merged = api("windowProjects", act="merge", project=project("Harbour"), into=project("Light"))
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/events", timeout=10) as events:
            time.sleep(1.2)
            shared = json.loads(book.read_text())
            assert [p["name"] for p in shared["projects"]] == ["Light"] and len(shared["projects"][0]["aliases"]) == 1
            shared["projects"][0]["name"] = "Lit"
            book.with_suffix(".new").write_text(json.dumps(shared))
            os.replace(book.with_suffix(".new"), book)
            while b'"projects"' not in events.readline():
                pass
        assert "since" in json.dumps(back(merged["step"], fails=True)) and homes()["Harbour · map"] == "Lit"
        shared["projects"][0]["name"] = "Light"
        book.write_text(json.dumps(shared, separators=(",", ":"), ensure_ascii=False))
        assert back(merged["step"])["left"] == 0 and homes() == before

        apart = api("windowProjects", act="apart", project=project("Harbour"))
        assert "Harbour" in book.read_text(), "another tool may have things in it"
        assert homes()["Harbour · map"] == "" and "Harbour" not in homes().values()
        assert api("createComposition", name="Harbour · new one", kind="film").get("project") is None, "a project taken apart came back"
        api("windowProjects", act="move", ids=[ids["Harbour · map"]], project=project("Light"))
        assert back(apart["step"])["left"] == 1
        assert homes()["Harbour · map"] == "Light" and homes()["Harbour · boats"] == "Harbour"
        api("windowProjects", fails=True, act="move", ids=[ids["Alone"]], project="gone")

        # a copy lives beside the first one, and what is deleted and comes back is where it was
        copy = api("duplicateComposition", compositionId=ids["Alone"])["id"]
        assert api("getComposition", compositionId=copy)["project"] == "Light"
        now = homes()
        api("deleteComposition", compositionId=ids["Alone"])
        api("windowPutBack", compositionId=ids["Alone"], index=0)
        assert homes() == now
        assert json.loads(Path(folder, "compositions", ids["Alone"], "composition.json").read_bytes()) == json.loads(kept), "moving changed the composition itself"
        engine.kill()
        engine.wait(5)
        engine = start()
        assert homes() == now
    finally:
        engine.kill()
        engine.wait(5)
print("projects: ok")
