"""Stage the pinned standalone codec for local comparisons. No package installation."""
import hashlib
from io import BytesIO
from pathlib import Path
import sys
import urllib.request
from zipfile import ZipFile

builds = {
    "linux": (
        "a0/2d/43c8522a2038e9d0e7dbdf3a61195ecc31ca576fb1527a528c877e87d973/imageio_ffmpeg-0.6.0-py3-none-manylinux2014_x86_64.whl",
        "c7e46fcec401dd990405049d2e2f475e2b397779df2519b544b8aab515195282",
        "ffmpeg-linux-x86_64-v7.0.2", "ffmpeg"),
    "windows": (
        "2c/c6/fa760e12a2483469e2bf5058c5faff664acf66cadb4df2ad6205b016a73d/imageio_ffmpeg-0.6.0-py3-none-win_amd64.whl",
        "02fa47c83703c37df6bfe4896aab339013f62bf02c5ebf2dce6da56af04ffc0a",
        "ffmpeg-win-x86_64-v7.1.exe", "ffmpeg.exe"),
}
url, digest, member, name = builds[sys.argv[1]]
out = Path(sys.argv[2])
out.mkdir(exist_ok=True,parents=True)
if len(sys.argv)==4:
    raw = Path(sys.argv[3]).read_bytes()
else:
    with urllib.request.urlopen("https://files.pythonhosted.org/packages/" + url,timeout=120) as response:
        raw = response.read()
if hashlib.sha256(raw).hexdigest()!=digest:
    raise SystemExit("Unexpected codec archive digest")
with ZipFile(BytesIO(raw)) as z:
    (out/name).write_bytes(z.read("imageio_ffmpeg/binaries/"+member))
    (out/name).chmod(0o755)
    (out/"imageio-ffmpeg.LICENSE").write_bytes(z.read("imageio_ffmpeg-0.6.0.dist-info/LICENSE"))

