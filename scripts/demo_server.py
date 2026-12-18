"""Run the built app with disposable history for browser checks and recordings."""

import os
import socket
import subprocess
import sys
import time
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


@contextmanager
def demo_server(tmp: Path) -> Iterator[str]:
    runs = tmp / "runs"
    runs.mkdir(exist_ok=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    url = f"http://127.0.0.1:{port}"
    server = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend.main:app",
            "--port",
            port,
            "--log-level",
            "warning",
        ],
        env={
            **os.environ,
            "DECAYLAB_DB": str(tmp / "history.sqlite"),
            "DECAYLAB_TRIAL_RUNS": str(runs),
        },
    )
    try:
        for _ in range(100):
            try:
                with urllib.request.urlopen(url + "/api/samples", timeout=1):
                    break
            except OSError:
                if server.poll() is not None:
                    raise
                time.sleep(0.1)
        else:
            raise TimeoutError("Local demo server did not become ready")
        yield url
    finally:
        server.terminate()
        server.wait(timeout=10)
