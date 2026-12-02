"""Local launcher: first stdout line is the authenticated connection handshake."""

import json
import logging
import os
import secrets
import socket
import sys
import threading
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

import uvicorn
from app.api.main import create_app


def main():
    log_dir = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "obsia"
    log_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    handler = RotatingFileHandler(log_dir / "app.log", maxBytes=500_000, backupCount=2)
    logging.getLogger("obsia").addHandler(handler)
    token = os.environ.get("OBSIA_TOKEN") or secrets.token_urlsafe(32)
    sock = socket.socket()
    sock.bind(("127.0.0.1", int(os.environ.get("OBSIA_PORT", "0"))))
    sock.listen(128)
    server = uvicorn.Server(
        uvicorn.Config(create_app(token=token), log_level="critical", access_log=False)
    )
    if os.environ.get("OBSIA_PARENT_PIPE") == "1":

        def parent_watch():
            sys.stdin.buffer.read()
            server.should_exit = True

        threading.Thread(target=parent_watch, daemon=True).start()

    def announce():
        while not server.started:
            if server.should_exit:
                return
            time.sleep(0.02)
        print(
            json.dumps({"url": f"http://127.0.0.1:{sock.getsockname()[1]}", "token": token}),
            flush=True,
        )

    threading.Thread(target=announce, daemon=True).start()
    server.run(sockets=[sock])


if __name__ == "__main__":
    main()
