#!/usr/bin/env python3
"""
True Growth (Smart Money) — BULLISH_DIVERGENCE when TVL change is negative but USD inflows
are positive (organic growth despite price drop). Uses DefiLlama /api/inflows/{protocol}/{timestamp}
(may require Pro API key) and protocols list for TVL change.
Run from skill root.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

PROTOCOLS_URL = "https://api.llama.fi/protocols"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

try:
    from defillama_pro import get_pro_key as _get_pro_key
except ImportError:
    _get_pro_key = None


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_json(url, headers=None):
    h = headers or {}
    h.setdefault("User-Agent", "DefiLlama-Watchdog/1.0")
    req = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError) as e:
        return None


def get_protocol_by_slug(protocols, slug):
    for p in protocols:
        if p.get("slug") == slug:
            return p
    return None


def fetch_inflows(protocol_slug, timestamp, pro_key=None):
    """Fetch inflows/outflows for protocol at date. Returns dict with outflows (negative = net inflow) or None."""
    path = f"/api/inflows/{protocol_slug}/{int(timestamp)}"
    if pro_key:
        url = f"https://pro-api.llama.fi/{pro_key}{path}"
    else:
        url = f"https://api.llama.fi{path}"
    data = fetch_json(url)
    return data if isinstance(data, dict) else None


def run_check(json_output=False):
    config = load_config()
    tg = config.get("true_growth") or {}
    if not tg.get("enabled", True):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "True growth check disabled"}))
        else:
            print("HEARTBEAT_OK")
        return

    watch_list = config.get("watch_list") or []
    if not watch_list:
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "No watch_list"}))
        else:
            print("HEARTBEAT_OK")
        return

    pro_key = (_get_pro_key(config) if _get_pro_key else None) or os.environ.get("DEFILLAMA_PRO_API_KEY") or tg.get("pro_api_key")
    protocols = fetch_json(PROTOCOLS_URL)
    if not protocols or not isinstance(protocols, list):
        if json_output:
            print(json.dumps({"status": "error", "alerts": [], "message": "Failed to fetch protocols"}))
        else:
            print("Error: Failed to fetch protocols", file=sys.stderr)
        sys.exit(1)

    # 24h ago, start of day UTC for inflows
    now = int(time.time())
    ts_24h = now - 86400
    day_start = (ts_24h // 86400) * 86400

    alerts = []
    alerts_payload = []

    for slug in watch_list:
        prot = get_protocol_by_slug(protocols, slug)
        if not prot:
            continue
        change_1d = prot.get("change_1d")
        if change_1d is None:
            change_1d = 0
        # TVL dropped (negative change)
        if change_1d >= 0:
            continue
        inflows_data = fetch_inflows(slug, day_start, pro_key)
        if not inflows_data:
            continue
        # outflows: negative value = net inflow; or use "inflows" if present
        outflows = inflows_data.get("outflows")
        inflows = inflows_data.get("inflows")
        net_inflow = None
        if inflows is not None and isinstance(inflows, (int, float)):
            net_inflow = float(inflows)
        if outflows is not None and isinstance(outflows, (int, float)):
            # negative outflows = money came in
            if net_inflow is None:
                net_inflow = -float(outflows)
        if net_inflow is None or net_inflow <= 0:
            continue
        name = prot.get("name") or slug
        msg = (
            f"BULLISH_DIVERGENCE: {name} TVL is down {abs(change_1d):.1f}% (24h) but had positive USD inflows "
            f"(+${net_inflow:,.0f}). Organic growth despite price drop."
        )
        alerts.append(msg)
        alerts_payload.append({
            "type": "bullish_divergence",
            "protocol": slug,
            "name": name,
            "tvl_change_1d_pct": change_1d,
            "net_inflow_usd": net_inflow,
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
