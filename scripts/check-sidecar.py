"""Verify the packaged executable without touching the user's study database."""

import json
import os
import subprocess
import tempfile
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix="obsia-sidecar-") as temporary:
    env = {
        **os.environ,
        "OBSIA_DATA_DIR": temporary + "/data",
        "XDG_STATE_HOME": temporary + "/state",
        "OBSIA_PARENT_PIPE": "1",
    }
    process = subprocess.Popen(
        [str(root / "dist/obsia-backend")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
    )
    try:
        connection = json.loads(process.stdout.readline())
        request = urllib.request.Request(
            connection["url"] + "/state", headers={"Authorization": "Bearer " + connection["token"]}
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            state = json.load(response)
            assert state["history"] == [] and state["goal"] is None
        process.stdin.close()
        assert process.wait(timeout=10) == 0
        print(
            "Sidecar passed: boot, bundled migrations, authenticated HTTP, empty SQLite state, parent-pipe shutdown."
        )
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
