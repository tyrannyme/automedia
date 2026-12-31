"""Independent localhost agents, a slow reader and abrupt daemon termination."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import hashlib
import http.client
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

binary = Path(sys.argv[1]).resolve()

@contextmanager
def daemon(root):
    proc = subprocess.Popen([binary,root],stderr=subprocess.PIPE,text=True)
    try:
        ready = proc.stderr.readline()
        assert "127.0.0.1:" in ready, ready
        yield proc,int(ready.split(":")[-1])
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=10)
        errors = proc.stderr.read()
        if errors:
            print(errors[-512:])

def api(port, operation, **data):
    conn = http.client.HTTPConnection("127.0.0.1",port,timeout=15)
    try:
        conn.request("POST","/api/"+operation,json.dumps(data),{"content-type":"application/json"})
        return json.load(conn.getresponse())
    finally:
        conn.close()

def write(port, id, rev, text):
    return api(port,"writeFile",compositionId=id,path="blocks/demo/script.js",encoding="utf8",content=text,expectedEtag=rev)

def verify(port,root,id):
    path = root/"compositions"/id
    doc = json.loads((path/"composition.json").read_bytes())
    log = [json.loads(line) for line in (path/".agent-activity.jsonl").read_bytes().splitlines()]
    assert doc["updatedAt"] == log[-1]["at"] and doc["id"]==id
    assert api(port,"getActivity",compositionId=id)["data"]==log
    assert json.loads((path.parent/".order.json").read_bytes())==dict(ids=[id])
    content = (path/"blocks/demo/script.js").read_text()
    got = api(port,"readFile",compositionId=id,path="blocks/demo/script.js")["data"]
    assert got["content"]==content and got["etag"]==hashlib.sha256(content.encode()).hexdigest()
    assert not (path.parent/".edit").exists()
    return got,len(log)

def exercise(root):
    with daemon(root) as (proc,port), ThreadPoolExecutor(24) as group:
        assert subprocess.run([binary,root],timeout=5,capture_output=True).returncode!=0
        stream = http.client.HTTPConnection("127.0.0.1",port,timeout=10)
        stream.request("GET","/events",headers={"Origin":"http://localhost:5000"})
        watch = stream.getresponse()
        assert watch.status==200 and watch.readline()==b":\n" and watch.readline()==b"\n"
        project = api(port,"createComposition",name="Study")
        assert project["ok"],project
        id = project["data"]["id"]
        def claim(i):
            return api(port,"claimComposition",compositionId=id,holder=str(i))
        claims = list(group.map(claim,range(24)))
        assert sum(c["ok"] for c in claims)==1,claims[:3]
        winner = next(c["data"]["holder"] for c in claims if c["ok"])
        assert all(c["ok"] or c["error"]["code"]=="composition_busy" for c in claims)
        assert api(port,"workspaceStatus",compositionId=id)["data"]["compositions"][0]["lease"]["holder"]==winner
        assert not api(port,"releaseComposition",compositionId=id,holder="other")["ok"]
        assert api(port,"releaseComposition",compositionId=id,holder=winner)["ok"]
        rev = ""
        for n in range(8):
            edits = list(group.map(lambda i:write(port,id,rev,f"{n}-{i}"),range(24)))
            assert sum(e["ok"] for e in edits)==1,edits[:2]
            assert all(e["ok"] or e["error"]["code"]=="revision_conflict" for e in edits)
            rev = next(e["data"]["etag"] for e in edits if e["ok"])
        for event in ["create_composition","claim_composition","release_composition"]+8*["write_file"]:
            line = watch.readline()
            assert line.startswith(b"data: ") and json.loads(line[6:])["type"]==event,line
            assert watch.readline()==b"\n"
        watch.close()
        stream.close()
        _,count = verify(port,root,id)
        assert count==9
        print("24 agents, 1 claim, 8/192 writes, 11 ordered events, 9 activity entries",flush=True)
    states = {}
    with ThreadPoolExecutor(1) as group:
        for j in range(24):
            with daemon(root) as (proc,port):
                before,count = verify(port,root,id)
                text = str(j)+"!"*65536
                task = group.submit(write,port,id,before["etag"],text)
                folder = root/"compositions"/".edit"
                end = time.monotonic()+5
                phase = ["0","1","2","plan.json"][j%4]
                while not task.done() and time.monotonic()<end:
                    if (folder/phase).exists():
                        break
                proc.kill()
                proc.wait(timeout=5)
                try:
                    task.result()
                except (OSError,http.client.HTTPException):
                    pass
            with daemon(root) as (_,port):
                after,total = verify(port,root,id)
                changed = after["content"]==text
                assert changed or after==before
                assert total==count+int(changed)
                states[changed] = states.get(changed,0)+1
        print("kill and restart",states)
        assert len(states)==2

with tempfile.TemporaryDirectory() as directory:
    exercise(Path(directory))

