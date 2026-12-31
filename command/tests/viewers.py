"""An edit without a viewer is cheap. Connecting a viewer backfills its thumbnail."""
import http.client
import json
import struct
import tempfile
import time
from pathlib import Path
from examples import daemon
from gallery import api

with tempfile.TemporaryDirectory() as tmp, daemon(True,Path(tmp)) as port:
    doc=api(port,"createComposition",name="Viewer",width=800,height=600)
    key=doc["id"]
    thumb=Path(tmp)/"compositions"/key/".automedia/thumbnail.png"
    time.sleep(.65)
    assert not thumb.exists()
    stream=http.client.HTTPConnection("127.0.0.1",port,timeout=35)
    stream.request("GET","/events")
    response=stream.getresponse()
    def ready():
        while line:=response.readline():
            if not line.startswith(b"data: "):continue
            event=json.loads(line[6:])
            if event["type"]=="thumbnail_ready" and event["compositionId"]==key:return
            assert event["type"]!="thumbnail_error",event
        raise RuntimeError("stream closed")
    ready()
    assert struct.unpack(">II",thumb.read_bytes()[16:24])==(240,180)
    for i in range(3):
        api(port,"updateSettings",compositionId=key,name=f"Viewer {i}")
    ready()
    stream.close()
    print("viewer backfill and edit refresh passed")
