#!/usr/bin/env python3
"""
DefiLlama Watchdog — Discovery/Initialization for first-run experience.
- Ensures assets/ exists and creates it if not.
- Optionally prompts for watched protocols or detects portfolio.json.
- Performs a dry run to verify internet connection to DefiLlama APIs.
Run from skill root: python3 scripts/init_skill.py
"""

import json
import os
import sys
import urllib.request
import urllib.error

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
ASSETS_DIR = os.path.join(SKILL_ROOT, "assets")
PORTFOLIO_PATH = os.path.join(ASSETS_DIR, "portfolio.json")
PORTFOLIO_EXAMPLE = os.path.join(ASSETS_DIR, "portfolio.json.example")
PROTOCOLS_URL = "https://api.llama.fi/protocols"
STABLECOINS_URL = "https://stablecoins.llama.fi/stablecoins"
HACKS_URL = "https://api.llama.fi/hacks"


def ensure_assets():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    print(f"OK assets/ at {ASSETS_DIR}")


def check_portfolio():
    if os.path.exists(PORTFOLIO_PATH):
        try:
            with open(PORTFOLIO_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            n = len(data) if isinstance(data, list) else 0
            print(f"OK portfolio.json found ({n} protocol(s))")
            return
        except Exception as e:
            print(f"WARN portfolio.json invalid: {e}")
    if os.path.exists(PORTFOLIO_EXAMPLE):
        print("TIP Copy assets/portfolio.json.example to assets/portfolio.json to enable hacks-vs-portfolio alerts.")
    else:
        print("TIP Add assets/portfolio.json (list of { \"id\": \"DefiLlamaProtocolId\", \"name\": \"...\" }) for hacks matching.")


def dry_run_url(label, url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "DefiLlama-Watchdog/1.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            _ = resp.read()
        print(f"OK {label} reachable")
        return True
    except (urllib.error.HTTPError, urllib.error.URLError, OSError) as e:
        print(f"WARN {label} failed: {e}")
        return False


def main():
    print("DefiLlama Watchdog — init / first-run check")
    print("===========================================")
    ensure_assets()
    check_portfolio()
    print("Checking DefiLlama APIs (dry run)...")
    dry_run_url("Protocols (TVL)", PROTOCOLS_URL)
    dry_run_url("Stablecoins (capital flow)", STABLECOINS_URL)
    dry_run_url("Hacks (metrics guard)", HACKS_URL)
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        watch = cfg.get("watch_list") or []
        print(f"OK config.json watch_list has {len(watch)} protocol(s)")
    else:
        print("WARN config.json not found; copy from example or create with watch_list, threshold.")
    print("Done. Run: python3 scripts/watchdog.py | scripts/capital_flow.py | scripts/metrics_guard.py | scripts/bridge_monitor.py")


if __name__ == "__main__":
    main()
