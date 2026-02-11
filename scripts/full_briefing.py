#!/usr/bin/env python3
"""
Full briefing (Security Audit) — runs the entire Execution Policy chain in one shot.

Use this when the user asks for a "Security Audit", "full briefing", "risk check", or
"run all checks". Executes: tvl_check → rotation_check → hacks_check (if portfolio) →
bridge_check → inflows_check → unlocks_check → revenue_check, respecting config.json
enabled flags. The agent then synthesizes the output using the Execution Policy table
in SKILL.md.

Usage:
  python3 scripts/full_briefing.py              # from skill root
  python3 scripts/full_briefing.py --json       # pass --json to all scripts

Exit: 0. Any script failure is reported to stderr but does not stop the chain.
"""

import argparse
import json
import os
import subprocess
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
PORTFOLIO_PATH = os.path.join(SKILL_ROOT, "assets", "portfolio.json")


def load_config():
    if not os.path.isfile(CONFIG_PATH):
        return {}
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def run_script(name: str, extra_args: list, label: str) -> bool:
    path = os.path.join(SCRIPT_DIR, name)
    if not os.path.isfile(path):
        print(f"[full_briefing] skip {label}: {name} not found", file=sys.stderr)
        return False
    print(f"\n--- {label} ({name}) ---", flush=True)
    try:
        result = subprocess.run(
            [sys.executable, path] + extra_args,
            cwd=SKILL_ROOT,
            timeout=120,
            check=False,
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        print(f"  timeout", file=sys.stderr)
        return False
    except Exception as e:
        print(f"  error: {e}", file=sys.stderr)
        return False


def main():
    parser = argparse.ArgumentParser(
        description="Run full DeFi Guardian briefing (Security Audit) — one-shot Execution Policy chain."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Pass --json to each script for structured output",
    )
    args = parser.parse_args()
    extra = ["--json"] if args.json else []

    config = load_config()
    has_portfolio = os.path.isfile(PORTFOLIO_PATH)

    def enabled(section: str) -> bool:
        s = config.get(section) or {}
        return s.get("enabled", True) if isinstance(s, dict) else False

    print("DeFi Guardian — Full Briefing (Security Audit)", flush=True)
    print(f"Skill root: {SKILL_ROOT}", flush=True)

    # Execution Policy order: tvl → rotation → hacks → bridge → inflows → unlocks → revenue
    run_script("watchdog.py", extra, "tvl_check")
    if enabled("capital_flow"):
        run_script("capital_flow.py", extra, "rotation_check")
    if enabled("metrics_guard") and has_portfolio:
        run_script("metrics_guard.py", extra, "hacks_check")
    if enabled("bridge"):
        run_script("bridge_monitor.py", extra, "bridge_check")
    if enabled("true_growth"):
        run_script("true_growth.py", extra, "inflows_check")
    if enabled("unlocks_monitor") and has_portfolio:
        run_script("unlocks_monitor.py", extra, "unlocks_check")
    if enabled("revenue_guard"):
        run_script("revenue_guard.py", extra, "revenue_check")

    print("\n--- Full briefing complete — synthesize output per SKILL.md Execution Policy ---", flush=True)
    sys.exit(0)


if __name__ == "__main__":
    main()
