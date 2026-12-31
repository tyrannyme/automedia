"""Compare decoded RGBA at repeated, backwards and sequential seeks."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from statistics import median

from PIL import Image, ImageChops

here = Path(__file__).resolve().parent
probe = Path(sys.argv[1]).resolve()
browser = os.environ["AUTOMEDIA_CHROMIUM_EXECUTABLE_PATH"]
rounds = int(sys.argv[2]) if len(sys.argv) > 2 else 3
order = [0, 23, 2, 17, 17, 1, 29, 3, 30, 0, 14, 8, 6, 5, 9, 10, 11, 12]
for w, h in [(1920,1080), (3840,2160)]:
    for ext in ("jpg","png"):
        url = (here / "step.html").as_uri() + ("#alpha" if ext == "png" else "")
        commands = [["node", here/"reference.mjs"], [probe,browser]]
        times = [[], []]
        with tempfile.TemporaryDirectory() as tmp:
            folders = [Path(tmp) / str(i) for i in range(2)]
            for folder in folders:
                folder.mkdir()
            for r in range(rounds+1):
                for i in [r%2, 1-r%2]:
                    cmd = commands[i] + [url, str(w), str(h), ext, folders[i] if not r else "-", *map(str,order)]
                    ns = int(subprocess.check_output(cmd, timeout=90))
                    if r:
                        times[i].append(round(len(order)*1e9/ns,2))
                if not r:
                    for j, frame in enumerate(order, 6):
                        a,b = [Image.open(folder / f"{j}.{ext}").convert("RGBA") for folder in folders]
                        assert a.size == b.size == (w,h)
                        assert not ImageChops.difference(a,b).getbbox(alpha_only=False), (w,h,ext,j,frame)
                        if ext == "png":
                            assert b.getpixel((w-1,h-1))[3] == 0
                            red,green,blue,alpha = b.getpixel((8,8))
                            assert alpha == 128 and abs(red - frame) <= 1, (frame,red,alpha)
            print(w,h,ext,"matched",len(order),"frames",times,[median(t) for t in times],flush=True)

