"""Open the EmberEstimate app (FastAPI + React) on this computer only.

    .venv/bin/python scripts/run_app.py             # real Phase 4 outputs in data/active_fire
    .venv/bin/python scripts/run_app.py --demo      # made-up demo data, to try the app
    .venv/bin/python scripts/run_app.py --build     # rebuild the front end first (needs Node)

Needs: pip install fastapi uvicorn (the `app` extra), and a built front end in web/dist
(cd web && npm install && npm run build). It serves 127.0.0.1 only.
"""

from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
DEMO_ROOT = ROOT / "outputs/demo_app"


def free_port(port: int) -> int:
    for candidate in range(port, port + 20):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    raise SystemExit("No free port found")


def build_front_end() -> None:
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("Node.js is needed to build the front end. On a Mac: brew install node")
    if not (WEB / "node_modules").exists():
        subprocess.run([npm, "install", "--no-audit", "--no-fund"], cwd=WEB, check=True)
    subprocess.run([npm, "run", "build"], cwd=WEB, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8600)
    parser.add_argument("--demo", action="store_true", help="use made-up demo data")
    parser.add_argument("--build", action="store_true", help="rebuild the front end first")
    parser.add_argument("--no-browser", action="store_true", help="do not open a browser tab")
    arguments = parser.parse_args()

    sys.path.insert(0, str(ROOT / "src"))
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
    except ImportError:
        raise SystemExit("Install the app server first:\n"
                         f"  uv pip install --python {sys.executable} fastapi uvicorn") from None

    if arguments.build or not (WEB / "dist/index.html").exists():
        print("Building the front end...", flush=True)
        build_front_end()

    if arguments.demo:
        os.environ["EMBER_ROOT"] = str(DEMO_ROOT)
        if not (DEMO_ROOT / "data/active_fire/DEMO").exists():
            from emberestimate.webapp.demo import write_demo

            print("Writing made-up demo data...", flush=True)
            write_demo(DEMO_ROOT)

    port = free_port(arguments.port)
    if port != arguments.port:
        print(f"Port {arguments.port} is busy (the app may already be open there); using {port}.")
    url = f"http://127.0.0.1:{port}"
    print(f"\nEmberEstimate: {url}  (Ctrl+C to stop)\n", flush=True)
    if not arguments.no_browser:
        threading.Timer(1.2, webbrowser.open, args=(url,)).start()

    import uvicorn

    uvicorn.run("emberestimate.webapp.app:app", host="127.0.0.1", port=port, log_level="warning")


if __name__ == "__main__":
    main()
