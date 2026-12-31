"""Measure incremental relay memory after one fully answered tool call per process."""
from examples import daemon
from pathlib import Path
import tempfile, subprocess, json, psutil, time, statistics, os

with tempfile.TemporaryDirectory() as tmp:
    for mode in ("node","native"):
        root=Path(tmp)/mode
        with daemon(mode=="native",root) as port:
            group=[]
            try:
                times=[]
                for i in range(12):
                    args=["node","cli/automedia.js"] if mode=="node" else ["out/native/automedia"]
                    start=time.perf_counter()
                    p=subprocess.Popen(args+["mcp","--port",str(port),"--library",str(root)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
                    group.append(p)
                    line=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(name="list_compositions",arguments={}))
                    print(json.dumps(line),file=p.stdin,flush=True)
                    assert "structuredContent" in json.loads(p.stdout.readline())["result"]
                    times.append(time.perf_counter()-start)
                reports=[psutil.Process(p.pid).memory_full_info() for p in group]
                print(mode,"first call ms",round(statistics.median(times)*1000,2),"mean rss/uss MiB",*[round(statistics.mean(getattr(r,k) for r in reports)/2**20,2) for k in ["rss","uss"]],flush=True)
            finally:
                for p in group:p.stdin.close()
                exits=[p.wait(timeout=10) for p in group]
                if any(exits):
                    print(mode,"relay exits",exits,flush=True)
                    assert mode=="node",exits
