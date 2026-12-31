"""An edit without a viewer is cheap. Connecting a viewer backfills its thumbnail, with something to see on it if there is anything."""
import http.client
import json
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from PIL import Image
from examples import daemon
from gallery import api

LATE='''window.automedia.registerRenderer(({frame})=>{
  document.body.innerHTML=frame<60?"":"<div style='position:absolute;left:100px;top:100px;width:300px;height:300px;background:#c33'></div>";
});'''

@contextmanager
def viewer(port,key):
    stream=http.client.HTTPConnection("127.0.0.1",port,timeout=35)
    stream.request("GET","/events")
    response=stream.getresponse()
    def ready(what="thumbnail_ready"):
        while line:=response.readline():
            if not line.startswith(b"data: "):continue
            event=json.loads(line[6:])
            if event["type"]==what and event["compositionId"]==key:return
            assert event["type"]!="thumbnail_error",event
        raise RuntimeError("stream closed")
    yield ready
    stream.close()

with tempfile.TemporaryDirectory() as tmp:
    def cover():
        image=Image.open(thumb).convert("RGBA")
        return image.size,len(image.getcolors(99999))
    with daemon(True,Path(tmp)) as port:
        key=api(port,"createComposition",name="Viewer",width=800,height=600)["id"]
        folder=Path(tmp)/"compositions"/key
        thumb=folder/".automedia/thumbnail.png"
        time.sleep(.65)
        assert not thumb.exists()
        with viewer(port,key) as ready:
            ready()
            assert cover()==((1,1),1),"nothing is in it, and one point says so"
            # empty in its middle: the first moment with something to see
            block=api(port,"createBlock",compositionId=key)
            (folder/"blocks"/block["asset"]/"script.js").write_text(LATE)
            for i in range(3):
                api(port,"updateSettings",compositionId=key,name=f"Viewer {i}")
            ready()
            size,colors=cover()
            assert size==(240,180) and colors>1,(size,colors)
            # a wall with big pictures asks for a large one, and hears that it is there. An edit makes it old
            large=folder/".automedia/cover.png"
            look=lambda:api(port,"windowLook",ids=[],large=[key])["large"]
            assert look()==[] and not large.exists()
            ready("cover_ready")
            assert look()==[key] and Image.open(large).size==(800,600)
            time.sleep(.05)
            api(port,"updateSettings",compositionId=key,name="Viewer again")
            assert look()==[]
            ready("cover_ready")
            assert look()==[key]
    # 0.8 left empty covers behind: they are drawn again, once
    Image.new("RGB",(240,180),"#0b0d1c").save(thumb)
    with daemon(True,Path(tmp)) as port,viewer(port,key) as ready:
        ready()
        assert cover()[1]>1
        drawn=thumb.stat().st_mtime_ns
    with daemon(True,Path(tmp)) as port,viewer(port,key):
        time.sleep(1.2)
        assert thumb.stat().st_mtime_ns==drawn
print("viewer backfill, edit refresh, large covers and covers with something to see passed")
