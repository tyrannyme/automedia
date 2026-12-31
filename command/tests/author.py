"""Exercise CLI and MCP on an empty temporary library with an isolated engine."""
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

with tempfile.TemporaryDirectory() as folder:
    os.environ["AUTO_PROJECTS_FILE"] = folder + "/projects.json"      # the names of whoever runs this stay out of it
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    command = [str(Path(sys.argv[1]).resolve()), "--library", folder, "--port", port]

    def run(*args, stdin=None, status=0, cwd=folder):
        p = subprocess.run(command + list(args), cwd=cwd, text=True, capture_output=True, timeout=20, input=stdin)
        assert p.returncode == status, (args, p.returncode, p.stdout, p.stderr)
        return p.stderr if status else p.stdout

    assert "create_composition" in run("create_compositoin", status=2)
    assert "compositionId" in run("check", status=2)
    assert "object" in run("create", "--input", "[]", status=2)
    assert "unknown" in run("window_approve", status=2).lower()
    assert "--input" in run("list", "--inpt", "{}", status=2)
    assert "compositionId" in run("show", "--input", '{"compositoinId":"X"}', status=2)
    assert "no engine" in run("status")
    with subprocess.Popen(command + ["daemon"], stderr=subprocess.PIPE, text=True) as engine:
        try:
            for _ in range(100):
                if str(engine.pid) in run("status"):
                    break
                time.sleep(.04)
            else:
                raise AssertionError("private engine failed to start")
            item = json.loads(run("create", "--input", "-", "--json", stdin='{"name":"Dawn"}'))
            data = json.dumps({"compositionId": item["compositionId"]})
            assert json.loads(run("show", "--input", data, "--json"))["name"] == "Dawn"
            assert "not_found" in run("show", "--input", '{"compositionId":"missing"}', status=1)
            # what it is meant to be: asked for once, said at once or later, and never something else
            assert item["kindGuessed"] and "kind" in item["next"]
            poster = json.loads(run("create", "--input", '{"name":"Poster","kind":"image"}', "--json"))
            assert poster["kind"] == "image" and "kindGuessed" not in poster and "next" not in poster
            changed = json.loads(run("edit", "--input", json.dumps({"compositionId": item["compositionId"], "kind": "film"}), "--json"))
            assert changed["kind"] == "film" and "kindGuessed" not in changed
            assert "image" in run("create", "--input", '{"name":"X","kind":"picture"}', status=1)
            # projects: by name, at once or later, and what the person placed stays there
            for name, project in (("One", "Lamp"), ("Two", "Lamp"), ("Lamp · three", None)):
                made = json.loads(run("create", "--input", json.dumps({"name": name, "kind": "film", **({"project": project} if project else {})}), "--json"))
                assert made["project"] == "Lamp", made
            assert json.loads(run("list_projects", "--json")) == {"projects": [{"name": "Lamp", "compositions": 3}], "withoutProject": 2, "here": "Lamp"}
            both = {"compositionIds": [item["compositionId"], poster["compositionId"]], "project": "Harbour"}
            assert json.loads(run("set_project", "--input", json.dumps(both), "--json")) == {"project": "Harbour", "moved": 2}
            assert json.loads(run("rename_project", "--input", '{"project":"harbour","name":"Port"}', "--json")) == {"project": "Port"}
            assert "already" in run("rename_project", "--input", '{"project":"Port","name":"lamp"}', status=1)
            assert "projcet" in run("set_project", "--input", '{"compositionIds":["x"],"projcet":"A"}', status=2)
            assert "not_found" in run("set_project", "--input", '{"compositionIds":["missing"],"project":"New"}', status=1)
            assert len(json.loads(run("list_projects", "--json"))["projects"]) == 2
            assert json.loads(run("set_project", "--input", json.dumps({"compositionIds": both["compositionIds"][:1], "project": None}), "--json")) == {"project": None, "moved": 1}
            assert "project" not in json.loads(run("show", "--input", data, "--json"))
            # a long list comes in pages, with nothing left out or twice
            ids = [c["compositionId"] for c in json.loads(run("list", "--json"))["result"]]
            seen, more = [], {}
            while more is not None:
                page = json.loads(run("list", "--input", json.dumps({"limit": 2, **more}), "--json"))
                assert page["total"] == len(ids) == 5 and len(page["result"]) <= 2 and all(c in page["result"][0] for c in ("name", "lease")), page
                seen += [c["compositionId"] for c in page["result"]]
                more = {"after": page["next"]} if "next" in page else None
            assert seen == ids
            # the folder an agent works in says which project it works on, until it works on two from there
            beds = Path(folder, "work", "garden", "beds")
            (beds / "north").mkdir(parents=True)

            def made(cwd, **given):
                return json.loads(run("create", "--input", json.dumps({"name": "New", "kind": "film", **given}), "--json", cwd=cwd)).get("project")

            assert made(beds.parent, project="Garden") == "Garden" == made(beds.parent) == made(beds / "north")
            assert made(beds, project="Beds") == "Beds" == made(beds / "north") and made(beds.parent) == "Garden"
            assert made(beds.parent, name="Lamp · four") == "Lamp", "its name says more than the folder"
            assert made(beds.parent, project="Shed") == "Shed" and made(beds.parent) is None and made(beds / "north") == "Beds"
            assert "here" not in json.loads(run("list_projects", "--json", cwd=beds.parent))
            assert "again" in run("list", "--input", '{"limit":2,"after":"missing"}', status=1) and "500" in run("list", "--input", '{"limit":0}', status=1)
            with subprocess.Popen(command + ["mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as relay:
                def ask(method, params):
                    print(json.dumps(dict(jsonrpc="2.0", method=method, id=1, params=params)), file=relay.stdin, flush=True)
                    return json.loads(relay.stdout.readline())["result"]

                names = [t["name"] for t in ask("tools/list", {})["tools"]]
                assert names.count("guide") == 1 and not any(n.startswith("window") for n in names)
                page = ask("tools/call", {"name":"guide", "arguments":{}})
                assert page["content"][0]["text"] == run("guide").strip()
                assert ask("tools/call", {"name":"list_compositions"})["structuredContent"]["result"] == json.loads(run("list", "--json"))["result"]
                relay.stdin.close()
                assert relay.wait(timeout=10) == 0
        finally:
            if engine.poll() is None:
                engine.terminate()
                engine.wait(timeout=10)
print("authoring: ok")
