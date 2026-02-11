#!/usr/bin/env python3
"""
Revenue Guard (Sustainability) — VALUE signal when protocol fees/revenue are growing
(price-to-fees improving). Uses DefiLlama GET /summary/fees/{protocol}. If fees/revenue
change_1d exceeds threshold, flag as potential value (revenue growing faster than market cap).
Run from skill root.
"""

import json
import os
import sys
import urllib.request
import urllib.error

FEES_SUMMARY_BASE = "https://api.llama.fi/summary/fees"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "DefiLlama-Watchdog/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
        return None


def run_check(json_output=False):
    config = load_config()
    rg = config.get("revenue_guard") or {}
    if not rg.get("enabled", True):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "Revenue guard disabled"}))
        else:
            print("HEARTBEAT_OK")
        return

    watch_list = config.get("watch_list") or []
    # Revenue guard can use a separate list or watch_list
    slugs = rg.get("protocols") or watch_list
    if not slugs:
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "No protocols to check"}))
        else:
            print("HEARTBEAT_OK")
        return

    change_threshold_pct = float(rg.get("revenue_change_threshold_pct") or 10.0)
    data_type = rg.get("dataType") or "dailyFees"  # dailyFees | dailyRevenue | dailyHoldersRevenue

    alerts = []
    alerts_payload = []

    for slug in slugs:
        url = f"{FEES_SUMMARY_BASE}/{urllib.request.quote(slug)}"
        if data_type != "dailyFees":
            url += f"?dataType={data_type}"
        data = fetch_json(url)
        if not data or not isinstance(data, dict):
            continue
        change_1d = data.get("change_1d")
        if change_1d is None:
            continue
        if float(change_1d) < change_threshold_pct:
            continue
        name = data.get("displayName") or data.get("name") or slug
        total24h = data.get("total24h") or 0
        msg = (
            f"VALUE: {name} fees/revenue up {change_1d:.1f}% (24h). "
            f"Revenue growing—potential P/S improvement if token price is flat or down."
        )
        alerts.append(msg)
        alerts_payload.append({
            "type": "value",
            "protocol": slug,
            "name": name,
            "change_1d_pct": change_1d,
            "total24h": total24h,
            "message": msg,
        })

    if json_output:
        out = {"status": "ok", "alerts": alerts_payload}
        if alerts_payload:
            out["message"] = "; ".join(alerts)
        print(json.dumps(out))
        return
    if alerts:
        for line in alerts:
            print(line)
    else:
        print("HEARTBEAT_OK")


if __name__ == "__main__":
    json_output = "--json" in sys.argv
    try:
        run_check(json_output=json_output)
    except Exception as e:
        if json_output:
            print(json.dumps({"status": "error", "alerts": [], "message": str(e)}))
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
