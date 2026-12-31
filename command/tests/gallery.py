"""Render the same authored gallery clips in private localhost libraries."""
import argparse, http.client, json, os, shutil, socket, subprocess, tempfile, time
from pathlib import Path
import psutil

def fixture(folder, name):
    source = Path("site/gallery") / ("opener" if name.startswith("opener") else name)
    meta = json.loads((source / "meta.json").read_text(encoding="utf8"))
    settings = meta["settings"]
    if name == "opener1080":
        settings.update(width=1920,height=1080,fps=60)
    if name == "opener4k":
        settings.update(width=3840,height=2160,fps=30)
    stamp = "2026-01-01T00:00:00.000Z"
    doc = dict(version=3,id=name,name=meta["name"],**settings,createdAt=stamp,updatedAt=stamp)
    root = folder / "compositions" / name
    block = root / "blocks/clip0"
    for d in ["assets","exports","music","blocks/clip0/fonts"]:
        (root/d).mkdir(parents=True,exist_ok=True)
    for target,face in [("poppins","poppins-latin-400"),("poppins-500","poppins-latin-500"),
                        ("dm-mono","dm-mono-latin-400"),("nunito","nunito-latin-600")]:
        shutil.copyfile(f"src/renderer/fonts/{face}-normal.woff2",block/f"fonts/{target}.woff2")
    html = Path("src/engine/examples/common.ts").read_text(encoding="utf8").split("=> "+chr(96)+"<!doctype")[1].split(chr(96))[0]
    (block/"index.html").write_text(("<!doctype"+html).replace("${title}",meta["name"]).replace("${body}",(source/"body.html").read_text(encoding="utf8")),encoding="utf8")
    for f in ["script.js","style.css"]:
        shutil.copyfile(source/f,block/f)
    if name in ("opener1080","opener4k"):
        with (block/"style.css").open("a") as f:
            f.write("\ncanvas {width:100vw;height:100vh}\n")
    track = dict(id="t0",kind="block",asset="clip0",name=meta["name"],color="#3B82F6",start=0,
                 duration=settings["durationSeconds"],trimStart=0,rate=1,volume=1,mute=True,lane=0)
    tracks = [track]
    if (source/"pattern.js").exists():
        tracks.append(dict(track,id="t1",kind="music",name="Music",asset="clip1",mute=False,lane=1))
        (root/"music/clip1").mkdir(exist_ok=True)
        shutil.copyfile(source/"pattern.js",root/"music/clip1/pattern.js")
    for file,value in [("composition",doc),("media",dict(tracks=tracks,markers=[])),("controls",dict(controls=[]))]:
        (root/(file+".json")).write_text(json.dumps(value))
    return meta.get("quality",60)

def api(port,op,**args):
    c = http.client.HTTPConnection("127.0.0.1",port,timeout=120)
    try:
        c.request("POST","/api/"+op,json.dumps(args),{"Content-Type":"application/json"})
        r = json.load(c.getresponse())
        if not r.get("ok"): raise RuntimeError(r)
        return r["data"]
    finally: c.close()

def ready(port,process):
    for _ in range(1000):
        if process.poll() is not None: raise RuntimeError("daemon stopped")
        try:
            c = http.client.HTTPConnection("127.0.0.1",port,timeout=1)
            c.request("GET","/health")
            assert json.load(c.getresponse())["pid"]==process.pid
            c.close()
            return
        except OSError: time.sleep(.01)
    raise TimeoutError()

def run(mode,out,names):
    with tempfile.TemporaryDirectory() as tmp, socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port = s.getsockname()[1]
        s.close()
        q = {name:fixture(Path(tmp),name) for name in names}
        cmd = ["node","cli/automedia-engine.js"] if mode=="node" else ["out/native/automedia","daemon"]
        t = time.monotonic()
        with subprocess.Popen(cmd+["--library",tmp,"--port",str(port)]) as p:
            try:
                ready(port,p)
                proc = psutil.Process(p.pid)
                print(mode,"start ms",round(1000*(time.monotonic()-t)),"rss MiB",round(proc.memory_info().rss/2**20),flush=True)
                for name in names:
                    t = time.monotonic()
                    job = api(port,"startExport",compositionId=name,format="mp4",quality=q[name])
                    peak = 0
                    while job["phase"] not in ["failed","completed","canceled"]:
                        time.sleep(.08)
                        try: peak = max(peak,sum(x.memory_info().rss for x in [proc]+proc.children(recursive=True)))
                        except psutil.Error: pass
                        job = api(port,"getExport",jobId=job["id"])
                    elapsed = time.monotonic()-t
                    assert job["phase"]=="completed",job
                    file = out/(mode+"-"+name+".mp4")
                    shutil.copyfile(job["outputPath"],file)
                    print(mode,name,q[name],round(elapsed,3),file.stat().st_size,round(peak/2**20),flush=True)
            finally: p.terminate()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("mode",choices=["node","native"])
    parser.add_argument("out",type=Path)
    parser.add_argument("names",nargs="+")
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True)
    run(args.mode,args.out,args.names)
