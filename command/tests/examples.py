"""Compare original and native daemons on identical unmodified snapshot copies."""
import argparse, json, os, shutil, socket, subprocess, tempfile, time
from contextlib import contextmanager
from pathlib import Path
from gallery import api,ready

@contextmanager
def daemon(native,root):
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    cmd=[str(Path("out/native/automedia").resolve())+(".exe" if os.name=="nt" else ""),"daemon"] if native else ["node","cli/automedia-engine.js"]
    with subprocess.Popen(cmd+["--port",str(port),"--library",str(root)],stderr=subprocess.DEVNULL) as p:
        try:
            ready(port,p)
            yield port
        finally:
            p.terminate()

def export(port,folder,id,fmt,**opts):
    job=api(port,"startExport",compositionId=id,format=fmt,**opts)
    end=time.monotonic()+120
    while job["phase"] not in ("completed","failed","canceled"):
        if time.monotonic()>end:raise TimeoutError()
        time.sleep(.06)
        job=api(port,"getExport",jobId=job["id"])
    if job["phase"]!="completed":raise ValueError(job.get("error",{}).get("code"))
    shutil.copyfile(job["outputPath"],str(folder)+"."+fmt)
    return job

def run(root,out,selected):
    from PIL import Image,ImageChops,ImageStat
    with daemon(False,root/"original") as original,daemon(True,root/"native") as new:
        failures=[]
        for name in selected:
            try:
                doc=api(original,"createComposition",example=name)
                id=doc["id"]
                folder=root/"original"/"compositions"/id
                shutil.copytree(folder,root/"native"/"compositions"/id)
                a=dict(compositionId=id)
                validation=[]
                for port,label in ((original,"node"),(new,"native")):
                    result=api(port,"validate",**a)
                    validation.append([result["ok"],[i["code"] for i in result["issues"]]])
                    if result["ok"]:
                        export(port,out/(label+"-"+name),id,"png",timeSeconds=.53)
                        if name in ("strudel-music","media-pair"):
                            export(port,out/(label+"-"+name),id,"wav")
                print(name,*validation,end=" ",flush=True)
                assert validation[0]==validation[1] and validation[0][0]==(name!="broken-script"),validation
                if all(r[0] for r in validation):
                    imgs=[Image.open(out/(label+"-"+name+".png")).convert("RGBA") for label in ["node","native"]]
                    error=ImageStat.Stat(ImageChops.difference(*imgs))
                    print("max",max(x[1] for x in error.extrema),"rmse",round(max(error.rms),3),flush=True)
                    assert not any(x[1] for x in error.extrema),error.extrema
                    if name in ("strudel-music","media-pair"):
                        import wave, array
                        def samples(label):
                            with wave.open(str(out/(label+"-"+name+".wav"))) as w:
                                return array.array("h",w.readframes(w.getnframes()))
                        x,y=samples("node"),samples("native")
                        assert len(x)==len(y)
                        peak=max(abs(a-b) for a,b in zip(x,y))
                        print("WAV",len(x),"samples, peak difference",peak,flush=True)
                        assert peak<=1
                else: print(flush=True)
            except Exception as e:
                failures.append(name)
                print(name,"ERROR",str(e)[:300],flush=True)
        assert not failures,failures

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("out",type=Path)
    p.add_argument("names",nargs="*")
    args=p.parse_args()
    args.out.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp),args.out,args.names or sorted(x.name for x in Path("out/native/runtime/examples").iterdir() if not Path("command/examples",x.name).exists()))   # those are newer than the app it compares with
