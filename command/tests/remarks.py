"""What a person says in the window and what agents answer, over HTTP and MCP: python3 command/tests/remarks.py PROGRAM"""
import base64, http.client, json, shutil, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path

program = Path(sys.argv[1]).resolve()
with socket.create_server(("127.0.0.1", 0)) as free:
    PORT = free.getsockname()[1]
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")


def ask(port, path, body, headers={}):
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=90)
    c.request("POST", path, json.dumps(body), {"content-type": "application/json", "accept": "application/json, text/event-stream", **headers})
    text = c.getresponse().read().decode()
    c.close()
    return text


class Engine:
    def __init__(self, library, port):
        self.port, self.library = port, library
        self.p = subprocess.Popen([program, "daemon", "--library", library, "--port", str(port)], stderr=subprocess.PIPE)
        for _ in range(200):
            try:
                self.api("listCompositions")
                return
            except OSError:
                time.sleep(0.02)
        raise SystemExit("the engine did not start")

    def raw(self, op, **input):
        return json.loads(ask(self.port, "/api/" + op, input))

    def api(self, op, **input):
        r = self.raw(op, **input)
        assert r["ok"], (op, r)
        return r["data"]

    def refuses(self, op, code, **input):
        r = self.raw(op, **input)
        assert not r["ok"] and r["error"]["code"] == code, (op, r)

    def tool(self, name, **input):
        text = ask(self.port, "/mcp", dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name=name, arguments=input)))
        return json.loads(next(l for l in text.splitlines() if l.startswith("data: "))[6:])["result"]

    def stop(self):
        self.p.kill()
        self.p.wait()


with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    e = Engine(folder / "library", PORT)
    try:
        one = e.api("createComposition", name="One")["id"]
        two = e.api("createComposition", name="Two")["id"]
        say = lambda id=one, **more: e.api("windowRemark", compositionId=id, act="make", view=dict(time=1.5), **more)["remark"]
        act = lambda r, act, id=one, **more: e.api("windowRemark", compositionId=id, act=act, remark=r["id"], **more)["remark"]
        kept = lambda id=one: e.api("windowRemarks", compositionId=id)

        # nobody has said anything
        assert e.api("remarkList") == dict(remarks=[]) and e.api("remarkWait", holder="ada", waitSeconds=0) == {}
        e.refuses("windowRemark", "invalid_input", compositionId=one, act="make", text="  ")
        e.refuses("remarkWait", "invalid_input", holder="person")

        # an agent waits, the person speaks, the agent has it at once, with the picture
        (folder / "seen.png").write_bytes(PNG)
        got = {}
        waits = threading.Thread(target=lambda: got.update(e.tool("remark_wait", holder="ada", compositionId=one, waitSeconds=60)))
        waits.start()
        time.sleep(0.4)
        assert waits.is_alive()
        began = time.time()
        first = say(text="Make it red", marks=[dict(n=1, at=[25, 50])], picture=str(folder / "seen.png"))
        waits.join(5)
        assert not waits.is_alive() and time.time() - began < 2, "the wait must end when something is said"
        q = got["structuredContent"]["remark"]
        assert q["id"] == first["id"] and q["text"] == "Make it red" and q["view"]["time"] == 1.5 and q["marks"][0]["at"] == [25, 50] and q["takenBy"] == "ada"
        assert [c["type"] for c in got["content"]] == ["text", "image"] and base64.b64decode(got["content"][1]["data"]) == PNG

        # taken: another agent doesn't get it, but can look at it
        assert e.api("remarkWait", holder="ben", waitSeconds=0) == {}
        assert e.api("remarkShow", holder="ben", remark=first["id"])["remark"]["takenBy"] == "ada"
        rows = e.tool("remark_list")["structuredContent"]["remarks"]
        assert len(rows) == 1 and rows[0]["composition"] == dict(id=one, name="One") and rows[0]["marks"] == 1
        assert [x.get("remarks") for x in e.api("workspaceStatus")["compositions"]].count(1) == 1

        # answered, written back, answered with done
        assert e.tool("remark_answer", holder="ada", remark=first["id"], text="Red now")["structuredContent"]["state"] == "answered"
        r = act(first, "write back", text="Darker")
        assert r["state"] == "waiting" and [a["by"] for a in r["answers"]] == ["ada", "person"]
        assert e.api("remarkWait", holder="ada", waitSeconds=0)["remark"]["id"] == first["id"]
        assert e.api("remarkAnswer", holder="ada", remark=first["id"], text="Done", done=True)["state"] == "done"
        assert act(first, "reopen")["state"] == "waiting" and act(first, "done")["state"] == "done"
        e.refuses("remarkAnswer", "invalid_input", holder="ada", remark=first["id"], text=" ")
        e.refuses("remarkShow", "not_found", holder="ada", remark="nothing")

        # deleted, put back, and any step taken back while nothing else happened
        second = say(text="Slower")
        was = act(second, "delete")
        assert [x["id"] for x in kept()["remarks"]] == [first["id"]]
        assert act(was, "put back")["text"] == "Slower" and len(kept()["remarks"]) == 2
        now = act(second, "done")
        back = lambda now: dict(compositionId=one, act="restore", to=second, was=now["updatedAt"])
        assert e.api("windowRemark", **back(now))["remark"]["state"] == "waiting"
        e.refuses("windowRemark", "conflict", **back(now))
        e.refuses("windowRemark", "not_found", compositionId=two, act="done", remark=second["id"])

        # approving closes what is open, tells who waits, and stands until something changes
        seen = e.api("getComposition", compositionId=one)["updatedAt"]
        e.refuses("windowApprove", "conflict", compositionId=one, seen="2020-01-01T00:00:00.000Z")
        r = e.api("windowApprove", compositionId=one, seen=seen)
        assert r["approved"] and [x["to"]["id"] for x in r["closed"]] == [second["id"]] and kept()["approved"]
        assert e.api("remarkWait", holder="ada", compositionId=one, waitSeconds=0) == dict(approved=True)
        assert not e.api("windowApprove", compositionId=one, verdict="none")["approved"] and not kept()["approved"]
        e.api("windowRemark", compositionId=one, act="restore", **{k: r["closed"][0][k] for k in ("to", "was")})

        # taken back in one go with the remarks it closed, but for one that something happened to since
        third = say(text="Louder")
        state = lambda: {x["text"]: x["state"] for x in kept()["remarks"]}
        r = e.api("windowApprove", compositionId=one)
        assert {"Slower": "done", "Louder": "done"}.items() <= state().items()
        assert e.api("windowApprove", compositionId=one, verdict="none", closed=r["closed"])["left"] == 0 and not kept()["approved"]
        assert {"Slower": "waiting", "Louder": "waiting"}.items() <= state().items()
        r = e.api("windowApprove", compositionId=one)
        act(third, "reopen"); act(third, "done")
        assert e.api("windowApprove", compositionId=one, verdict="none", closed=r["closed"])["left"] == 1
        assert {"Slower": "waiting", "Louder": "done"}.items() <= state().items()

        # a file that is changed beside the engine takes the approval back too, and what the person looked at counts
        e.api("windowApprove", compositionId=one)
        home = Path(kept()["folder"])
        files, content = (e.api("windowOpen", compositionId=one)[k] for k in ("files", "content"))
        (home / "exports").mkdir(exist_ok=True)
        (home / "exports/film.mp4").write_text("a file that was made")
        assert kept()["approved"]
        (home / "assets").mkdir(exist_ok=True)
        (home / "assets/note.txt").write_text("somebody was here")
        assert not kept()["approved"]
        assert e.api("windowOpen", compositionId=one)["content"] != content
        e.refuses("windowApprove", "conflict", compositionId=one, files=files)
        assert not kept()["approved"]
        # one that was given before the files counted still stands
        e.api("windowApprove", compositionId=one)
        review = json.loads((home / ".review.json").read_text())
        del review["files"]
        (home / ".review.json").write_text(json.dumps(review))
        assert kept()["approved"]
        e.api("windowApprove", compositionId=one)
        time.sleep(0.005)
        e.api("updateSettings", compositionId=one, name="One more")
        assert not kept()["approved"], "a change takes the approval back"
        rows = {x["id"]: x for x in e.api("windowLibrary")["compositions"]}
        assert rows[one]["waiting"] == 0 and rows[one]["approved"] is False and rows[one]["name"] == "One more"

        # a deleted composition comes back where it was, with what was said
        order = [x["id"] for x in e.api("listCompositions")]
        e.api("deleteComposition", compositionId=one)
        e.refuses("windowRemarks", "not_found", compositionId=one)
        assert e.api("windowPutBack", compositionId=one, index=order.index(one))["name"] == "One more"
        assert [x["id"] for x in e.api("listCompositions")] == order and len(kept()["remarks"]) == 3
        e.refuses("windowPutBack", "conflict", compositionId=one)

        # changes by hand: all or none, turned round they go back, and what an agent changed since stays
        three = e.api("createComposition", name="Three", example="controls-knobs")["id"]
        have = e.api("windowOpen", compositionId=three)
        assert have["about"]["name"] == "Three" and not have["lost"] and have["remarks"] == [] and have["activity"]
        track, knob = have["media"]["tracks"][0], have["controls"]["controls"][0]
        moved, turned = dict(track, name="Knobs", start=1.5), dict(knob, value=knob["value"])
        turned["value"] = knob["max"] if knob["type"] == "range" else knob["value"]
        steps = [dict(kind="track", id=track["id"], **{"from": track, "to": moved}), dict(kind="control", id=knob["id"], **{"from": knob, "to": turned}),
                 dict(kind="marker", id="m1", **{"from": None, "to": dict(id="m1", timeSeconds=1, label="Here")}), dict(kind="setting", id="name", **{"from": "Three", "to": "3"})]
        back = [dict(x, **{"from": x["to"], "to": x["from"]}) for x in steps]
        now = e.api("windowEdit", compositionId=three, say="Moved it", changes=steps)
        assert now["about"]["name"] == "3" and now["media"]["tracks"][0]["start"] == 1.5 and now["media"]["markers"][0]["label"] == "Here" and now["controls"]["controls"][0] == turned
        assert now["activity"][-1]["operation"] == "change_by_hand" and now["activity"][-1]["detail"] == dict(say="Moved it")
        e.api("putMarker", compositionId=three, marker=dict(id="m1", timeSeconds=0.4, label="There"))
        e.refuses("windowEdit", "conflict", compositionId=three, changes=back)
        assert e.api("getMedia", compositionId=three)["tracks"][0]["start"] == 1.5, "refused as a whole"
        e.api("putMarker", compositionId=three, marker=dict(id="m1", timeSeconds=1, label="Here"))
        old = e.api("windowEdit", compositionId=three, changes=back)
        assert old["media"] == have["media"] and old["controls"] == have["controls"] and old["about"]["name"] == "Three"
        e.refuses("windowEdit", "not_found", compositionId=three, changes=[dict(kind="track", id="new", **{"from": None, "to": dict(track, id="new", lane=5, asset="gone")})])
        (folder / "library/compositions" / three / "blocks" / track["asset"] / "index.html").unlink()
        assert e.api("windowOpen", compositionId=three)["lost"] == [track["id"]]

        # what was deleted is listed, the newest first, until it is put back
        for id in (three, one):
            e.api("deleteComposition", compositionId=id)
        gone = e.api("windowTrash")["compositions"]
        assert [x["id"] for x in gone] == [one, three] and gone[1]["name"] == "Three" and (Path(gone[1]["folder"]) / "composition.json").exists(), gone
        e.api("windowPutBack", compositionId=one, index=0)
        assert [x["id"] for x in e.api("windowTrash")["compositions"]] == [three]
        # an id that begins like another one is another one
        root = Path(kept()["folder"]).parent
        for id in ("boat", "boat-4k"):
            shutil.copytree(root / two, root / id)
            about = json.loads((root / id / "composition.json").read_text())
            (root / id / "composition.json").write_text(json.dumps(dict(about, id=id, name=id)))
        for id in ("boat", "boat-4k"):
            e.api("deleteComposition", compositionId=id)
        assert e.api("windowPutBack", compositionId="boat", index=0)["name"] == "boat"
        assert e.api("windowPutBack", compositionId="boat-4k", index=0)["name"] == "boat-4k"

        # killed: all of it is there after
        e.stop()
        e = Engine(folder / "library", PORT)
        assert [x["text"] for x in kept()["remarks"]] == ["Make it red", "Slower", "Louder"]
        names = [t["name"] for t in json.loads(next(l for l in ask(e.port, "/mcp", dict(jsonrpc="2.0", id=1, method="tools/list")).splitlines() if l.startswith("data: "))[6:])["result"]["tools"]]
        assert "remark_wait" in names and not any(n.startswith("window") for n in names)
    finally:
        e.stop()
print("remarks: ok")
