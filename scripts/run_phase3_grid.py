"""Run the Phase 3 round-2 training grid, one process per (config, seed), resumable.

Each run gets its own process group, a wall-clock timeout and a stall watchdog (no log
growth for ``--stall`` seconds kills the whole group). Finished runs (evaluation.json
present) are skipped; incomplete run folders are moved to ``failed/`` before a retry.
"""

import argparse
import os
import shutil
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path("outputs/training/phase3")
CONFIGS = Path("configs/train/phase3")
ALL = [17, 23, 42]
# (stage, config, seeds, minutes per seed estimated from round 1 on the RTX 4070)
GRID = [
    ("R2.1 seeds", "post_only_resnet18", [23, 42], 5),
    ("R2.1 seeds", "difference_resnet18", [23, 42], 4),
    ("R2.1 seeds", "siamese_resnet18_dbn", [23, 42], 4),
    ("R2.3 3-class", "post_only_resnet18_3class", ALL, 5),
    ("R2.3 3-class", "siamese_resnet18_dbn_3class", ALL, 5),
    ("R2.4 efficiency", "post_only_efficientnet_b0", ALL, 6),
    ("R2.4 efficiency", "siamese_efficientnet_b0", ALL, 7),
    ("R2.4 efficiency", "post_only_mobilenet_v3_small", ALL, 4),
    ("R2.4 efficiency", "siamese_mobilenet_v3_small", ALL, 5),
    ("R2.5 GE01", "post_only_resnet18_ge01", ALL, 5),
    ("R2.5 GE01", "siamese_resnet18_dbn_ge01", ALL, 5),
    ("R2.6 ablation", "siamese_resnet18_dbn_nomask", ALL, 4),
    ("R2.6 ablation", "siamese_resnet18_dbn_tierA", ALL, 3),
    ("R2.6 ablation", "siamese_resnet18_dbn_focal", ALL, 4),
    ("R2.6 ablation", "siamese_resnet18_dbn_nojitter", ALL, 4),
    ("R2.6 ablation", "post_only_resnet18_nomask", ALL, 5),
]


def run_name(config, seed):
    sys.path.insert(0, "src")
    from ember_estimate.training.phase3 import read_config

    settings = read_config(CONFIGS / f"{config}.yaml")
    return f"{settings['name']}-{settings['task']}-s{seed}"


def run_one(config, seed, timeout, stall):
    name = run_name(config, seed)
    output = ROOT / name
    if (output / "evaluation.json").exists():
        return name, "cached", 0.0
    if output.exists():  # crashed earlier: keep the evidence, retry from scratch
        failed = ROOT / "failed" / f"{name}-{datetime.now(UTC):%Y%m%dT%H%M%S}"
        failed.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(output, failed)
    log = ROOT / "logs" / f"{name}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, "-m", "ember_estimate.training.phase3",
               "--config", str(CONFIGS / f"{config}.yaml"), "--seeds", str(seed)]
    started = time.monotonic()
    with log.open("w") as stream:
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT,
                                   env=os.environ | {"PYTHONPATH": "src"},
                                   start_new_session=True)
        last_size, last_change = 0, time.monotonic()
        while process.poll() is None:
            time.sleep(10)
            size = log.stat().st_size
            if size != last_size:
                last_size, last_change = size, time.monotonic()
            reason = ("timeout" if time.monotonic() - started > timeout else
                      "stalled" if time.monotonic() - last_change > stall else None)
            if reason:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
                return name, f"FAILED {reason}", time.monotonic() - started
    status = "ok" if process.returncode == 0 else f"FAILED exit {process.returncode}"
    return name, status, time.monotonic() - started


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stages", nargs="*", help="only these stage prefixes, e.g. R2.1")
    parser.add_argument("--timeout", type=int, default=3600)
    parser.add_argument("--stall", type=int, default=900)
    parser.add_argument("--list", action="store_true", help="print the run list and exit")
    args = parser.parse_args()
    grid = [g for g in GRID if not args.stages or any(g[0].startswith(s) for s in args.stages)]
    runs = [(stage, config, seed, minutes) for stage, config, seeds, minutes in grid
            for seed in seeds]
    pending = [r for r in runs if not (ROOT / run_name(r[1], r[2]) / "evaluation.json").exists()]
    print(f"{len(runs)} runs, {len(pending)} to do, estimated GPU time "
          f"{sum(r[3] for r in pending) / 60:.1f} h", flush=True)
    for stage, config, seed, minutes in runs:
        print(f"  {stage:16} {config:34} seed {seed}  ~{minutes} min", flush=True)
    if args.list:
        return
    failures = []
    for done, (stage, config, seed, _) in enumerate(runs, 1):
        name, status, seconds = run_one(config, seed, args.timeout, args.stall)
        print(f"[{datetime.now(UTC):%H:%M:%S}] {done}/{len(runs)} {stage} {name}: {status} "
              f"({seconds / 60:.1f} min)", flush=True)
        if status.startswith("FAILED"):
            failures.append(name)
    print("failures:", failures or "none", flush=True)


if __name__ == "__main__":
    main()
