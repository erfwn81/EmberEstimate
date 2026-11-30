"""Build the Explorer data if needed, then open the plain-language Explorer app.

    .venv/bin/python scripts/run_explorer.py            # build if missing, then open
    .venv/bin/python scripts/run_explorer.py --rebuild  # rebuild the data first

Local only (loopback): the app shows restricted satellite photos and inspection records.
"""

import argparse
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "outputs/explorer/eaton_houses.parquet"


def free_port(port: int) -> int:
    for candidate in range(port, port + 20):
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    raise SystemExit("No free port found")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--port", type=int, default=8510)
    arguments = parser.parse_args()
    environment = os.environ | {"PYTHONPATH": str(ROOT / "src")}
    if arguments.rebuild or not DATA.exists():
        command = [sys.executable, "-W", "ignore", str(ROOT / "scripts/build_explorer_data.py")]
        if shutil.which("systemd-run"):
            command = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=12G",
                       "-p", "MemorySwapMax=4G", *command]
        print("Building Explorer data (about a minute)...", flush=True)
        subprocess.run(command, cwd=ROOT, env=environment, check=True)
    port = free_port(arguments.port)
    if port != arguments.port:
        print(f"Port {arguments.port} is busy (the Explorer may already be open at "
              f"http://127.0.0.1:{arguments.port}); using {port}.")
    print(f"\nEmberEstimate Explorer: http://127.0.0.1:{port}  (Ctrl+C to stop)\n", flush=True)
    os.chdir(ROOT)
    app = [sys.executable, "-m", "streamlit", "run", "app_explorer.py", "--server.address",
           "127.0.0.1", "--server.port", str(port), "--browser.gatherUsageStats", "false"]
    os.execvpe(app[0], app, environment)


if __name__ == "__main__":
    main()
