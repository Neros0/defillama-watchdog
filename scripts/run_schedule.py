#!/usr/bin/env python3
"""
Run the DeFi Guardian skill on a fixed interval (e.g. every 5 or 10 minutes).
Use this to get alerts sooner without relying on OpenClaw's heartbeat alone.

Usage:
  python3 scripts/run_schedule.py              # every 10 minutes (default)
  python3 scripts/run_schedule.py --minutes 5 # every 5 minutes
  python3 scripts/run_schedule.py --minutes 10 --json

Runs: watchdog → capital_flow → metrics_guard → bridge_monitor → true_growth → unlocks_monitor → revenue_guard
then sleeps. Press Ctrl+C to stop.
"""

import argparse
import os
import subprocess
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
SCRIPTS = [
    "watchdog.py",
    "capital_flow.py",
    "metrics_guard.py",
    "bridge_monitor.py",
    "true_growth.py",
    "unlocks_monitor.py",
    "revenue_guard.py",
]


def main():
    parser = argparse.ArgumentParser(description="Run DeFi Guardian checks every N minutes.")
    parser.add_argument(
        "--minutes",
        type=float,
        default=10,
        help="Minutes between full runs (default: 10)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Pass --json to each script for structured output",
    )
    args = parser.parse_args()

    if args.minutes < 1:
        print("--minutes must be >= 1", file=sys.stderr)
        sys.exit(1)

    interval_secs = int(args.minutes * 60)
    extra = ["--json"] if args.json else []

    print(f"DeFi Guardian schedule: every {args.minutes} min (skill root: {SKILL_ROOT})")
    print("Press Ctrl+C to stop.\n")

    run = 0
    while True:
        run += 1
        print(f"--- Run #{run} ---")
        for name in SCRIPTS:
            path = os.path.join(SCRIPT_DIR, name)
            if not os.path.isfile(path):
                continue
            try:
                subprocess.run(
                    [sys.executable, path] + extra,
                    cwd=SKILL_ROOT,
                    timeout=120,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                print(f"  {name}: timeout", file=sys.stderr)
            except Exception as e:
                print(f"  {name}: {e}", file=sys.stderr)
        print()
        try:
            time.sleep(interval_secs)
        except KeyboardInterrupt:
            print("Stopped.")
            break


if __name__ == "__main__":
    main()
