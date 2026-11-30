"""Run every Phase 4 stage in order, one heavy step at a time, then optionally open the app.

  1. fetch     public inputs (idempotent; existing files are kept)   [skip: --skip-fetch]
  2. build     forecast dataset, inspected (DINS) population + Stage 2 timing audit
  3. build     forecast dataset, regional population
  4. stage 1   static baseline and published-model replication (Palisades)
  5. stage 3   forecast models, out-of-fold on Palisades (DINS and regional)
  6. stage 4   Eaton test - runs only once; skipped when its lock/report already exists
  7. stage 5   local forecast replay app                              [--serve]

Each step runs in a subprocess under `systemd-run --user --scope -p MemoryMax=12G
-p MemorySwapMax=4G` when systemd-run is available (the repository's memory-cap rule).

    .venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
    .venv/bin/python scripts/active_fire/run_all.py --app-only
"""

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts/active_fire"
EATON_LOCK = ROOT / "reports/active_fire/eaton_test.json"
FETCH_STEPS = ["goes", "viirs", "hrrr", "footprints", "perimeter", "terrain", "landfire"]


def run(label: str, arguments: list[str], cap: bool = True):
    command = [sys.executable, "-W", "ignore", *arguments]
    if cap and shutil.which("systemd-run"):
        command = ["systemd-run", "--user", "--scope", "-q", "-p", "MemoryMax=12G",
                   "-p", "MemorySwapMax=4G", *command]
    environment = os.environ | {"PYTHONPATH": str(ROOT / "src")}
    print(f"\n=== {label}", flush=True)
    started = time.monotonic()
    subprocess.run(command, cwd=ROOT, env=environment, check=True)
    print(f"=== {label}: done in {time.monotonic() - started:.0f} s", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--skip-fetch", action="store_true",
                        help="use the inputs already in data/active_fire/raw")
    parser.add_argument("--serve", action="store_true",
                        help="start the loopback-only forecast replay app at the end")
    parser.add_argument("--app-only", action="store_true",
                        help="skip the stages and only start the app on existing outputs")
    parser.add_argument("--port", type=int, default=8503)
    arguments = parser.parse_args()
    if arguments.app_only:
        arguments.serve = True
    else:
        run_stages(arguments)
    serve(arguments)


def run_stages(arguments):
    if not arguments.skip_fetch:
        run("1/7 fetch public inputs", [str(SCRIPTS / "fetch_inputs.py"), *FETCH_STEPS],
            cap=False)
    run("2/7 build dataset (inspected) + timing audit", [str(SCRIPTS / "build_dataset.py")])
    run("3/7 build dataset (regional)",
        [str(SCRIPTS / "build_dataset.py"), "--population", "regional"])
    run("4/7 stage 1 static baseline", [str(SCRIPTS / "stage1_static.py")])
    run("5/7 stage 3 Palisades (inspected)",
        [str(SCRIPTS / "stage3_dynamic.py"), "--population", "dins"])
    run("5/7 stage 3 Palisades (regional)",
        [str(SCRIPTS / "stage3_dynamic.py"), "--population", "regional"])
    if EATON_LOCK.exists():
        print(f"\n=== 6/7 Eaton test skipped: already scored once ({EATON_LOCK.name} exists; "
              "protocol revision 3 allows a single scoring)")
    else:
        run("6/7 Eaton test (single scoring)", [str(SCRIPTS / "eaton_test.py")])
    print("\nReports: reports/active_fire/*.json   Write-up: docs/ACTIVE_FIRE_RESULTS.md")


def free_port(port: int, tries: int = 20) -> int:
    """First port from ``port`` upward that nothing is listening on (loopback)."""
    import socket

    for candidate in range(port, port + tries):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            if probe.connect_ex(("127.0.0.1", candidate)) != 0:
                return candidate
    raise SystemExit(f"No free port in {port}-{port + tries - 1}")


def serve(arguments):
    if arguments.serve:
        port = free_port(arguments.port)
        if port != arguments.port:
            print(f"\nPort {arguments.port} is busy (an app may already be running there: "
                  f"http://127.0.0.1:{arguments.port}). Using {port} instead.", flush=True)
        arguments.port = port
    app = [sys.executable, "-m", "streamlit", "run", "app.py", "--server.address", "127.0.0.1",
           "--server.port", str(arguments.port), "--browser.gatherUsageStats", "false"]
    if arguments.serve:
        print(f"\n=== 7/7 forecast replay app: http://127.0.0.1:{arguments.port} "
              "(sidebar: 'Forecast replay · active fire'; Ctrl+C to stop)", flush=True)
        environment = os.environ | {"PYTHONPATH": str(ROOT / "src"), "EMBER_FORECAST": "1"}
        os.chdir(ROOT)
        os.execvpe(app[0], app, environment)
    print("Start the app with:  EMBER_FORECAST=1 PYTHONPATH=src " + " ".join(app))


if __name__ == "__main__":
    main()
