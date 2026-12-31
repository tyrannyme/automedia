"""The same generic fixed-width face should be used in the reference and native still."""
import tempfile
from pathlib import Path
from PIL import Image, ImageChops
from examples import daemon, export
from gallery import api

script = """
const canvas = document.body.appendChild(document.createElement("canvas"));
canvas.width = 560;
canvas.height = 180;
const ctx = canvas.getContext("2d");
window.automedia.registerRenderer(() => {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#207679";
  for (let i = 0; i < 6; i++) {
    ctx.font = (13 + i * 2) + "px monospace";
    ctx.fillText("0:25.5 | MWim 123456789", 10.25 + i / 3, 24 + i * 27);
  }
});
"""

with tempfile.TemporaryDirectory() as folder:
    root = Path(folder)
    for mode in ["reference", "native"]:
        library = root / mode
        with daemon(mode == "native", library) as port:
            key = api(port, "createComposition", name="Fixed width")["id"]
            block = api(port, "createBlock", compositionId=key)
            path = library / "compositions" / key / "blocks" / block["asset"] / "script.js"
            path.write_text(script)
            export(port, root / mode, key, "png", timeSeconds=.7)
    with Image.open(root / "reference.png") as a, Image.open(root / "native.png") as b:
        assert a.getbbox()
        assert not ImageChops.difference(a.convert("RGBA"), b.convert("RGBA")).getbbox(alpha_only=False)
    print("Canvas monospace text matched")
