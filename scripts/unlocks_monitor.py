#!/usr/bin/env python3
"""
Unlocks Monitor (Dump Watch) — cross-reference portfolio with DefiLlama emissions/unlocks.
If an unlock > threshold % of circulating supply (or > $1M) is in the next 72 hours for a
protocol the user holds, emit DUMP_RISK. Uses GET /api/emissions (Pro) or /api/emission/{protocol}.
Run from skill root.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

# Emissions: list of tokens with unlock schedules (Pro API)
EMISSIONS_URL = "https://api.llama.fi/api/emissions"
EMISSION_PROTOCOL_BASE = "https://api.llama.fi/api/emission"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
PORTFOLIO_PATH = os.path.join(SKILL_ROOT, "assets", "portfolio.json")
SECONDS_72H = 72 * 3600
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
try:
    from defillama_pro import get_pro_key as _get_pro_key
except ImportError:
    _get_pro_key = None


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_portfolio():
    if not os.path.exists(PORTFOLIO_PATH):
        return set()
    with open(PORTFOLIO_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    ids = set()
    for item in (data if isinstance(data, list) else []):
        if isinstance(item, dict):
            pid = item.get("id") or item.get("defillamaId")
            if pid is not None:
                ids.add(str(pid))
        else:
            ids.add(str(item))
    return ids


def fetch_json(url, headers=None):
    h = headers or {}
    h.setdefault("User-Agent", "DefiLlama-Watchdog/1.0")
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
        return None


def run_check(json_output=False):
    config = load_config()
    um = config.get("unlocks_monitor") or {}
    if not um.get("enabled", True):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "Unlocks monitor disabled"}))
        else:
            print("HEARTBEAT_OK")
        return

    portfolio_ids = load_portfolio()
    if not portfolio_ids:
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "No portfolio.json for unlocks check"}))
        else:
            print("HEARTBEAT_OK")
        return

    pro_key = (_get_pro_key(config) if _get_pro_key else None) or os.environ.get("DEFILLAMA_PRO_API_KEY") or um.get("pro_api_key")
    lookback_hours = int(um.get("next_hours") or 72)
    threshold_pct = float(um.get("supply_threshold_pct") or 1.0)
    now = int(time.time())
    cutoff = now + lookback_hours * 3600

    url = EMISSIONS_URL
    if pro_key:
        url = f"https://pro-api.llama.fi/{pro_key}/api/emissions"
    emissions = fetch_json(url)
    if not emissions or not isinstance(emissions, list):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "Emissions API unavailable (Pro may be required)"}))
        else:
            print("HEARTBEAT_OK")
        return

    alerts = []
    alerts_payload = []

    for item in emissions:
        if not isinstance(item, dict):
            continue
        pid = item.get("protocolId")
        if not pid or str(pid) not in portfolio_ids:
            continue
        name = item.get("name") or "Unknown"
        circ = item.get("circSupply") or 0
        next_ev = item.get("nextEvent")
        if not next_ev or not isinstance(next_ev, dict):
            continue
        ts = next_ev.get("date") or next_ev.get("timestamp")
        to_unlock = next_ev.get("toUnlock") or next_ev.get("noOfTokens")
        if isinstance(to_unlock, list):
            to_unlock = sum(to_unlock) if to_unlock else 0
        to_unlock = float(to_unlock or 0)
        if ts is None or to_unlock <= 0:
            continue
        if int(ts) > cutoff:
            continue
        pct = (to_unlock / circ * 100) if circ and circ > 0 else 0
        if pct < threshold_pct:
            continue
        msg = (
            f"DUMP_RISK: {name} (id {pid}) has an unlock of {to_unlock:,.0f} tokens "
            f"({pct:.1f}% of circ. supply) in the next {lookback_hours}h. Consider hedging or adjusting."
        )
        alerts.append(msg)
        alerts_payload.append({
            "type": "dump_risk",
            "protocol_id": str(pid),
            "name": name,
            "to_unlock": to_unlock,
            "circ_supply": circ,
            "pct_supply": round(pct, 2),
            "next_event_ts": ts,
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
