"""Drive each MCP tool and localhost operation on separate disposable daemons."""
import http.client, json, re, tempfile, time, os, subprocess, sys
from pathlib import Path
from examples import daemon
from gallery import api

def tool(port,name,args):
    c=http.client.HTTPConnection("127.0.0.1",port,timeout=120)
    try:
        request=dict(jsonrpc="2.0",id=1,method="tools/call",params=dict(name=name,arguments=args))
        c.request("POST","/mcp",json.dumps(request),{"Accept":"application/json, text/event-stream","Content-Type":"application/json"})
        raw=c.getresponse().read().decode()
        answer=json.loads(next(line[6:] for line in raw.splitlines() if line.startswith("data: ")))
        result=answer["result"]
        if result.get("isError"):raise ValueError(name,result["content"][0]["text"][:200])
        return result["structuredContent"]
    finally:c.close()

def exercise(port,root,via_tools):
    used={}
    def call(name,/,**params):
        spelling=re.sub(r"([A-Z])",lambda m:"_"+m[1].lower(),name)
        if via_tools:
            if name=="importAsset":params["path"]=params.pop("source")
            if name=="reorderCompositions":params["compositionIds"]=params.pop("ids")
            result=tool(port,spelling,params)
        else:result=api(port,name,**params)
        used[spelling if via_tools else name]=result
        return result
    key="compositionId" if via_tools else "id"
    jobkey="jobId" if via_tools else "id"
    call("listExamples")
    call("getRuntimeCatalog")
    call("getRuntimeTypes")
    project=call("createComposition",name="Parity")
    cid=project[key]
    a=dict(compositionId=cid)
    call("listCompositions")
    call("claimComposition",**a,holder="writer",ttlSeconds=60)
    call("workspaceStatus",**a)
    call("releaseComposition",**a,holder="writer")
    call("getComposition",**a)
    call("updateSettings",**a,width=320,height=180,background="#313131",fps=12)
    block=call("createBlock",**a)
    music=call("createMusicBlock",**a)
    call("putTrack",**a,track=dict(block,duration=2))
    call("deleteTrack",**a,trackId=music["id"])
    call("getMedia",**a)
    call("putMarker",**a,marker=dict(id="intro",timeSeconds=.4,label="Intro"))
    call("deleteMarker",**a,markerId="intro")
    call("putControl",**a,control=dict(id="dark",type="toggle",label="Dark",value=True))
    call("listControls",**a)
    call("deleteControl",**a,controlId="dark")
    source=str(Path("fixtures/fps-guns.mp4").resolve())
    asset=call("importAsset",**a,source=source)
    call("probeMedia",**a,**asset)
    call("listFiles",**a)
    call("readFile",**a,path="blocks/"+block["asset"]+"/style.css")
    call("writeFile",**a,path="notes.txt",encoding="utf8",content="Hello",expectedEtag="")
    call("deleteFile",**a,path="notes.txt")
    snap=call("saveProject",**a,path=str(root/"parity"))
    copy=call("importProject",path=snap["path"])["composition"][key]
    call("reorderCompositions",ids=[cid,copy])
    call("deleteComposition",compositionId=copy)
    call("validate",**a)
    call("getActivity",**a)
    if not via_tools:
        call("duplicateComposition",**a)
        call("checkLoopSeam",**a)
    job=call("startExport",**a,format="png",timeSeconds=.5)
    deadline=time.monotonic()+60
    while job["phase"] not in ("completed","failed","canceled"):
        assert time.monotonic()<deadline
        time.sleep(.05)
        job=call("getExport",jobId=job[jobkey])
    assert job["phase"]=="completed",job
    if not via_tools:
        call("listExportJobs")
        call("listExports",**a)
        file=call("newestExport",**a)
        call("copyExport",**a,fileName=file["fileName"],destination=str(root/"copied.png"))
        assert (root/"copied.png").read_bytes()==Path(job["outputPath"]).read_bytes()
    job=call("startExport",**a,format="mp4",quality=80)
    # Cancel at the same phase on both engines. Before capture the filename is optional.
    while job["phase"] in ("queued","loading","probing"):
        assert time.monotonic()<deadline
        time.sleep(.01)
        job=(tool(port,"get_export",dict(jobId=job[jobkey])) if via_tools else api(port,"getExport",jobId=job[jobkey]))
    call("cancelExport",jobId=job[jobkey])
    return used,snap["path"]

def normalized(obj,folder,port):
    def clean(value):
        if isinstance(value,dict):
            return {k:clean(v) for k,v in value.items() if k not in {"createdAt","updatedAt","at","until","mtimeMs","bytes"}}
        if isinstance(value,list):return [clean(v) for v in value]
        if isinstance(value,str):
            value=value.replace(str(folder),"ROOT").replace("127.0.0.1:"+str(port),"LOCAL")
            return re.sub(r"\b([cbsjt])[a-f0-9]{12}\b",r"\1<ID>",value)
        return value
    return clean(obj)

if __name__=="__main__":
    differences=[]
    with tempfile.TemporaryDirectory() as td:
        for via in (False,True):
            path=Path(td)/("tools" if via else "api")
            reference=path/"current"
            native=path/"native"
            with daemon(False,reference) as old,daemon(True,native) as new:
                x,a=exercise(old,reference,via)
                y,b=exercise(new,native,via)
                assert set(x)==set(y)
                if via:
                    tools=json.loads(Path("out/native/automedia.json").read_text())["tools"]["tools"]
                    assert set(y)=={t["name"] for t in tools}
                else:assert len(y)==41
                for port,file in [(old,b),(new,a)]:
                    imported=api(port,"importProject",path=file)
                    assert imported["composition"]["name"]=="Parity" and imported["catalogMismatch"]==False
                x,y=normalized(x,reference,old),normalized(y,native,new)
                print("MCP" if via else "HTTP",len(x),"exercised",flush=True)
                for name,value in x.items():
                    if value==y[name]:continue
                    differences.append(name)
                    before,after=[json.dumps(r,sort_keys=True) for r in [value,y[name]]]
                    i=next((i for i,(p,q) in enumerate(zip(before,after)) if p!=q),min(len(before),len(after)))
                    print(name,"current",before[max(0,i-22):i+120],"native",after[max(0,i-22):i+120],flush=True)
    assert not differences,differences
