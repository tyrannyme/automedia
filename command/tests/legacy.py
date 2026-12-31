"""Both daemons can open a project saved before the block timeline."""
from pathlib import Path
import tempfile, json
from examples import daemon,api

with tempfile.TemporaryDirectory() as tmp:
    for native in (False,True):
        root=Path(tmp)/str(native)
        project=root/"compositions/legacy"
        project.mkdir(parents=True)
        date="2026-01-01T00:00:00.000Z"
        doc=dict(version=2,id="legacy",name="Old page",width=640,height=360,fps=24,
                 durationSeconds=3,background="transparent",createdAt=date,updatedAt=date,entry="index.html")
        for f,data in [("composition",doc),("media",dict(tracks=[],markers=[])),("controls",dict(controls=[]))]:
            (project/(f+".json")).write_text(json.dumps(data))
        source={"index.html":"<main></main>","script.js":"void 0","style.css":"main{color:red}"}
        for f,text in source.items():(project/f).write_text(text)
        with daemon(native,root) as port:
            a=dict(compositionId="legacy")
            assert api(port,"getComposition",**a)["version"]==3
            track,=api(port,"getMedia",**a)["tracks"]
            assert track["kind"]=="block" and track["duration"]==3
            for f,text in source.items():
                assert not (project/f).exists()
                assert (project/"blocks"/track["asset"]/f).read_text()==text
        print("native" if native else "reference","migration passed")
