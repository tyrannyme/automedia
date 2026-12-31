"""Exercise only commands attached to a dedicated, PID-checked daemon."""
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
from gallery import api, ready

def exercise(root, cmd):
    with socket.socket() as socket_:
        socket_.bind(("127.0.0.1",0))
        port=socket_.getsockname()[1]
    options=["--library",str(root),"--port",str(port)]
    def run(*args):
        result=subprocess.run([*cmd,*args,*options],capture_output=True,timeout=20,text=True)
        assert not result.returncode,result.stderr
        return result.stdout.strip()
    version=run("--version")
    help_text=run("--help")
    for name in ["daemon","mcp","status","stop","import"]:
        assert name in help_text
    with subprocess.Popen([*cmd,"daemon",*options],stderr=subprocess.PIPE,text=True) as p:
        try:
            ready(port,p)
            status=json.loads(run("status"))
            assert status["pid"]==p.pid and status["version"]==version and status["ok"]
            project=api(port,"createComposition",name="CLI")
            snap=api(port,"saveProject",compositionId=project["id"],path=str(root/"cli"))
            copied=json.loads(run("import",snap["path"]))["composition"]
            assert copied["name"]=="CLI" and copied["id"]!=project["id"]
            request=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(name="list_compositions",arguments={}))
            with subprocess.Popen([*cmd,"mcp",*options],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as relay:
                print(json.dumps(request),file=relay.stdin,flush=True)
                result=json.loads(relay.stdout.readline())["result"]["structuredContent"]
                relay.stdin.close()
                relay.wait(timeout=10)
                assert len(result["result"])==2,result
            assert json.loads(run("status"))["pid"]==p.pid
            assert str(p.pid) in run("stop")
            p.wait(timeout=10)
            return version
        finally:
            if p.poll() is None:p.terminate()

with tempfile.TemporaryDirectory() as tmp:
    reference=exercise(Path(tmp)/"old",["node","cli/automedia.js"])
    binary="out/native/automedia"+(".exe" if os.name=="nt" else "")
    assert exercise(Path(tmp)/"new",[binary])==reference
    print("daemon, status, import, mcp, stop, help and version passed")
