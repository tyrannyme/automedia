"""Exercise the quality dial with reproducible, full-frame moving grain."""
import random
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image

probe, codec = (str(Path(arg).resolve()) for arg in sys.argv[1:3])
with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    rng = random.Random(405)
    width, height, fps = 320, 180, 24
    files = []
    for index in range(fps * 3):
        image = Image.frombytes("L", (width, height), rng.randbytes(width * height))
        path = root / f"{index}.jpg"
        image.convert("RGB").save(path, quality=92)
        files.append(path)
    previous = 0
    for q in [1, 20, 40, 60, 70, 80, 90, 100]:
        output = root / f"grain-{q}.mp4"
        subprocess.run([probe, codec, "mp4", output, str(width), str(height), str(fps),
                        str(q), "solid", "", *files], timeout=60, check=True)
        size = output.stat().st_size
        print(q, size)
        assert size > previous
        if q == 80:
            # One second of buffer plus the three-second rate allowance
            # and 8 KiB for MP4 headers and the sample index.
            assert size <= width * height * fps * .265 * 4 / 8 + 8192
        previous = size
