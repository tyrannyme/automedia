"""A running Linux daemon must launch its own workers across an upgrade."""
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from examples import export
from gallery import api, ready


if sys.platform == "linux":
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        source = Path("out/native").resolve()
        binary = root / "automedia"
        shutil.copy2(source / "automedia", binary)
        shutil.copy2(source / "automedia.json", root)
        (root / "runtime").symlink_to(source / "runtime")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        with subprocess.Popen([binary, "daemon", "--port", str(port),
                               "--library", root / "library"]) as daemon:
            try:
                ready(port, daemon)
                key = api(port, "createComposition", example="motion-clock")["id"]
                # The replacement deliberately cannot serve the old worker protocol.
                replacement = root / "replacement"
                replacement.touch()
                replacement.replace(binary)
                export(port, root / "shot", key, "png", timeSeconds=.7)
                assert (root / "shot.png").stat().st_size
                print("Running daemon still renders after executable replacement")
            finally:
                daemon.terminate()
