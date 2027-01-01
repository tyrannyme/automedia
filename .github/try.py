#!/usr/bin/env python3
"""An agent's first steps with the packed command, over MCP: try.py PROGRAM FOLDER. It makes a composition and a picture of it."""
import json
import subprocess
import sys
import time
from pathlib import Path

program, room = sys.argv[1], Path(sys.argv[2])
library, picture = room / "library", room / "picture.png"
relay = subprocess.Popen([program, "mcp", "--library", str(library), "--port", "47999"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
asked = 0


def ask(method, /, **params):
    global asked
    asked += 1
    relay.stdin.write(json.dumps(dict(jsonrpc="2.0", id=asked, method=method, params=params)) + "\n")
    relay.stdin.flush()
    answer = json.loads(relay.stdout.readline())
    assert "error" not in answer, answer
    return answer["result"]


def tool(name, /, **arguments):
    result = ask("tools/call", **dict(name=name, arguments=arguments))
    assert not result.get("isError"), result
    told = result["structuredContent"]
    return told.get("result", told)


ask("initialize", protocolVersion="2025-06-18", capabilities={}, clientInfo=dict(name="try", version="1"))
print(len(ask("tools/list")["tools"]), "tools")
made = tool("create_composition", name="First")
one = made.get("compositionId") or made["id"]
job = tool("start_export", compositionId=one, format="png", path=str(picture))
until = time.time() + 300
while job["phase"] not in ("completed", "failed", "canceled") and time.time() < until:
    time.sleep(0.5)
    job = tool("get_export", jobId=job.get("jobId") or job["id"])
assert job["phase"] == "completed", job
assert picture.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", "it is no picture"
print("a picture of", picture.stat().st_size, "bytes")
relay.stdin.close()
relay.wait(20)
