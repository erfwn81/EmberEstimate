"""Run every Phase 4 stage in order, one heavy step at a time, then optionally open the app.

  1. fetch     public inputs (idempotent; existing files are kept)   [skip: --skip-fetch]
  2. build     forecast dataset, inspected (DINS) population + Stage 2 timing audit
  3. build     forecast dataset, regional population
  4. stage 1   static baseline and published-model replication (Palisades)
     (skipped when the published feature table is not in data/active_fire/external)
  5. stage 3   forecast models, out-of-fold on Palisades (DINS and regional)
  6. stage 4   Eaton test - runs only once; skipped when its lock/report already exists
  7. rev. 4    vegetation (NAIP 2024), neighbour and fire-shape features   [skip: --skip-r4]
  8. rev. 4    tuned new model, out-of-fold on Palisades + exploratory Eaton second look
  9. rev. 5    Park Fire 2024 (clean third-fire test): labels, inputs, datasets, features,
               models frozen on both LA fires, then a single Park score   [skip: --skip-park]
 10. app       the local web app (FastAPI + React)                   [--serve]

Each step runs in a subprocess under `systemd-run --user --scope -p MemoryMax=12G
-p MemorySwapMax=4G` when systemd-run is available (the repository's memory-cap rule).

    .venv/bin/python scripts/active_fire/run_all.py --skip-fetch --serve
    .venv/bin/python scripts/active_fire/run_all.py --app-only

Revision-4 training checkpoints every fold (data/active_fire/r4_checkpoints), so rerunning after
an interruption resumes where it stopped and gives the same scores.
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
PARK_LOCK = ROOT / "reports/active_fire/park_test.json"
PARK_MODELS = ROOT / "outputs/active_fire/models_r5/manifest.json"
PUBLISHED_TABLE = ROOT / "data/active_fire/external/farajpoor/structure_features.parquet"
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
    parser.add_argument("--skip-r4", action="store_true",
                        help="skip the revision-4 features and models (steps 7-8)")
    parser.add_argument("--skip-park", action="store_true",
                        help="skip the Park Fire test (revision 5, step 9)")
    parser.add_argument("--trials", type=int, default=25,
                        help="tuning trials per fold for the new model (registered: 25)")
    parser.add_argument("--port", type=int, default=8600)
    arguments = parser.parse_args()
    if arguments.app_only:
        arguments.serve = True
    else:
        run_stages(arguments)
    serve(arguments)


def run_stages(arguments):
    if not arguments.skip_fetch:
        run("1/10 fetch public inputs", [str(SCRIPTS / "fetch_inputs.py"), *FETCH_STEPS],
            cap=False)
    run("2/10 build dataset (inspected) + timing audit", [str(SCRIPTS / "build_dataset.py")])
    run("3/10 build dataset (regional)",
        [str(SCRIPTS / "build_dataset.py"), "--population", "regional"])
    if PUBLISHED_TABLE.exists():
        run("4/10 stage 1 static baseline", [str(SCRIPTS / "stage1_static.py")])
    else:
        print(f"\n=== 4/10 stage 1 skipped: {PUBLISHED_TABLE.relative_to(ROOT)} is missing "
              "(the published replication is on record in docs/ACTIVE_FIRE_RESULTS.md)")
    run("5/10 stage 3 Palisades (inspected)",
        [str(SCRIPTS / "stage3_dynamic.py"), "--population", "dins"])
    run("5/10 stage 3 Palisades (regional)",
        [str(SCRIPTS / "stage3_dynamic.py"), "--population", "regional"])
    if EATON_LOCK.exists():
        print(f"\n=== 6/10 Eaton test skipped: already scored once ({EATON_LOCK.name} exists; "
              "protocol revision 3 allows a single scoring)")
    else:
        run("6/10 Eaton test (single scoring)", [str(SCRIPTS / "eaton_test.py")])
    if not arguments.skip_r4:
        run("7/10 revision-4 features (NAIP vegetation, neighbours, fire shape)",
            [str(SCRIPTS / "build_r4_features.py")])
        for population in ("dins", "regional"):
            run(f"8/10 revision-4 new model ({population})",
                [str(SCRIPTS / "stage_r4.py"), "--population", population,
                 "--trials", str(arguments.trials)])
    if not arguments.skip_park:
        run_park(arguments)
    print("\nReports: reports/active_fire/*.json   Write-up: docs/ACTIVE_FIRE_RESULTS.md")


def run_park(arguments):
    """Revision 5: the Park Fire as a clean test. The score step runs once, ever."""
    if PARK_LOCK.exists():
        print(f"\n=== 9/10 Park test skipped: already scored once ({PARK_LOCK.name} exists; "
              "protocol revision 5 allows a single scoring)")
        return
    run("9/10 Park labels and pre-fire footprints",
        [str(ROOT / "scripts/phase3_sources.py"), "dins", "footprints", "associate", "fallback",
         "--event", "park"], cap=False)
    if not arguments.skip_fetch:
        run("9/10 Park public inputs",
            [str(SCRIPTS / "fetch_inputs.py"), *FETCH_STEPS, "--area", "park2024"], cap=False)
    for population in ("dins", "regional"):
        run(f"9/10 Park dataset ({population})",
            [str(SCRIPTS / "build_dataset.py"), "--population", population,
             "--area", "park2024"])
    run("9/10 Park revision-4 features", [str(SCRIPTS / "build_r4_features.py"),
                                         "--fires", "park"])
    if not PARK_MODELS.exists():
        run("9/10 Park models (fitted on Palisades + Eaton only, then frozen)",
            [str(SCRIPTS / "park_test.py"), "fit", "--trials", str(arguments.trials)])
    run("9/10 Park test (single scoring)", [str(SCRIPTS / "park_test.py"), "score"])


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
    app = [sys.executable, str(ROOT / "scripts/run_app.py"), "--port", str(arguments.port)]
    if arguments.serve:
        print(f"\n=== 10/10 web app: http://127.0.0.1:{arguments.port} (Ctrl+C to stop)",
              flush=True)
        environment = os.environ | {"PYTHONPATH": str(ROOT / "src")}
        os.chdir(ROOT)
        os.execvpe(app[0], app, environment)
    print("Start the app with:  PYTHONPATH=src " + " ".join(app))


if __name__ == "__main__":
    main()
