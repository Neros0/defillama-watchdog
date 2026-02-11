#!/usr/bin/env python3
"""
Metrics Guard — Yield & Risk: cross-reference user portfolio with DefiLlama Recent Hacks.
If a protocol in the user's portfolio appears in the hacks list within the lookback window,
emit an EMERGENCY alert.
Uses https://api.llama.fi/hacks (no API key). Run from skill root.
"""

import json
import os
import sys
import time
import urllib.request

HACKS_URL = "https://api.llama.fi/hacks"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
PORTFOLIO_PATH = os.path.join(SKILL_ROOT, "assets", "portfolio.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_portfolio():
    if not os.path.exists(PORTFOLIO_PATH):
        return None
    with open(PORTFOLIO_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    # Normalize: list of {"id": "1599", "name": "Aave"} or ["1599", "1183"]
    ids = set()
    for item in data if isinstance(data, list) else []:
        if isinstance(item, dict):
            pid = item.get("id") or item.get("defillamaId")
            if pid is not None:
                ids.add(str(pid))
        else:
            ids.add(str(item))
    return ids if ids else None


def fetch_hacks():
    req = urllib.request.Request(
        HACKS_URL,
        headers={"User-Agent": "DefiLlama-Watchdog/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def run_check(json_output=False):
    config = load_config()
    mg = config.get("metrics_guard") or {}
    if not mg.get("enabled", True):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "Metrics guard disabled"}))
        else:
            print("HEARTBEAT_OK")
        return

    lookback_days = int(mg.get("hacks_lookback_days") or 7)
    portfolio_ids = load_portfolio()
    now = int(time.time())
    cutoff = now - (lookback_days * 86400)

    try:
        hacks = fetch_hacks()
    except Exception as e:
        print(f"Error fetching hacks: {e}", file=sys.stderr)
        sys.exit(1)

    alerts = []
    alerts_data = []
    recent = [h for h in hacks if isinstance(h, dict) and (h.get("date") or 0) >= cutoff]

    if portfolio_ids:
        for h in recent:
            hid = h.get("defillamaId")
            if hid is None:
                continue
            if str(hid) in portfolio_ids:
                name = h.get("name") or "Unknown"
                amount = h.get("amount")
                amt_str = f" ${amount:,.0f}" if isinstance(amount, (int, float)) else ""
                msg = (
                    f"EMERGENCY: A protocol in your portfolio was listed in Recent Hacks: {name}{amt_str} lost. "
                    f"Check DefiLlama Hacks and secure your position."
                )
                alerts.append(msg)
                alerts_data.append({"type": "emergency", "hack_name": name, "amount": amount, "message": msg})
    else:
        # No portfolio: optional summary (e.g. "5 hacks in last 7 days") — only if user wants
        # For now we do nothing so we don't spam; user must add portfolio to get value.
        pass

    if json_output:
        out = {"status": "ok", "alerts": alerts_data}
        if alerts_data:
            out["message"] = " ".join(alerts)
        print(json.dumps(out))
        return
    if alerts:
        for line in alerts:
            print(line)
    else:
        print("HEARTBEAT_OK")


if __name__ == "__main__":
    json_out = "--json" in sys.argv
    try:
        run_check(json_output=json_out)
    except Exception as e:
        if json_out:
            print(json.dumps({"status": "error", "alerts": [], "message": str(e)}))
        else:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
