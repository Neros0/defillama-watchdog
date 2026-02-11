#!/usr/bin/env python3
"""
Bridge Volume Surge Monitor — compares current 24h bridge volume per chain to a 7-day
average and prints BRIDGE_SURGE when a chain's volume spikes (e.g. next "Hot Chain").
Uses DefiLlama Bridge API: get/bridges/bridgevolume/{chain}.
Stores history in assets/last_bridge_data.json. Run from skill root.
"""

import json
import os
import sys
import time
import urllib.request
import urllib.error

# DefiLlama Bridge API: free api.llama.fi or Pro with key (get/bridges/bridgevolume/{chain})
BRIDGE_VOLUME_FREE = "https://api.llama.fi/bridges/bridgevolume"
BRIDGE_VOLUME_PRO = "https://pro-api.llama.fi"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
MEMORY_PATH = os.path.join(SKILL_ROOT, "assets", "last_bridge_data.json")
SECONDS_PER_DAY = 86400
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
try:
    from defillama_pro import get_pro_key as _get_pro_key
except ImportError:
    _get_pro_key = None


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_bridge_history():
    if not os.path.exists(MEMORY_PATH):
        return {}
    with open(MEMORY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_bridge_history(data):
    assets_dir = os.path.dirname(MEMORY_PATH)
    os.makedirs(assets_dir, exist_ok=True)
    with open(MEMORY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def fetch_bridge_volume(chain, pro_key=None):
    """Fetch 24h bridge volume for one chain. Returns float or None on error."""
    path = f"/bridges/bridgevolume/{urllib.request.quote(chain)}"
    urls = []
    if pro_key:
        urls.append(f"{BRIDGE_VOLUME_PRO}/{pro_key}{path}")
    urls.append(f"{BRIDGE_VOLUME_FREE}{path}")
    for url in urls:
        req = urllib.request.Request(url, headers={"User-Agent": "DefiLlama-Watchdog/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())
        except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
            continue
        if isinstance(data, (int, float)):
            return float(data)
        if isinstance(data, dict):
            v = data.get("volume") or data.get("volume24h") or data.get("totalVolume") or data.get("total")
            if v is not None:
                return float(v)
        if isinstance(data, list) and len(data) > 0:
            # Some APIs return [volume]
            return float(data[0] if isinstance(data[0], (int, float)) else 0)
    return None


def run_check(json_output=False):
    config = load_config()
    bridge_cfg = config.get("bridge") or {}
    if not bridge_cfg.get("enabled", True):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "Bridge monitor disabled"}))
        else:
            print("HEARTBEAT_OK")
        return

    chains = bridge_cfg.get("chains") or ["Ethereum", "Arbitrum", "Base", "Solana", "Polygon"]
    surge_multiplier = float(bridge_cfg.get("surge_multiplier") or 2.0)  # e.g. 2.0 = 200% of 7d avg
    pro_key = (_get_pro_key(config) if _get_pro_key else None) or os.environ.get("DEFILLAMA_PRO_API_KEY") or bridge_cfg.get("pro_api_key")
    history = load_bridge_history()
    today = int(time.time()) // SECONDS_PER_DAY
    alerts = []
    alerts_payload = []

    # Ensure history has per-chain list of { "day": unix_day, "volume24h": number }
    if "chains" not in history:
        history["chains"] = {}

    for chain in chains:
        vol = fetch_bridge_volume(chain, pro_key)
        if vol is None:
            continue
        vol = float(vol)
        chain_hist = history["chains"].setdefault(chain, [])
        # Append today's volume (dedupe by day)
        chain_hist = [h for h in chain_hist if h.get("day") != today]
        chain_hist.append({"day": today, "volume24h": vol})
        chain_hist.sort(key=lambda x: x["day"])
        # Keep last 7 days
        chain_hist = chain_hist[-7:]
        history["chains"][chain] = chain_hist

        if len(chain_hist) < 2:
            continue
        avg = sum(h["volume24h"] for h in chain_hist[:-1]) / (len(chain_hist) - 1) or 1
        if avg <= 0:
            continue
        ratio = vol / avg
        if ratio >= surge_multiplier:
            msg = (
                f"BRIDGE_SURGE: Bridge volume into {chain} is {ratio:.1f}x the recent average "
                f"(24h: {vol:,.0f} vs ~{avg:,.0f} avg). Potential hot chain."
            )
            alerts.append(msg)
            alerts_payload.append({"type": "bridge_surge", "chain": chain, "ratio": ratio, "volume24h": vol, "avg": avg})

    save_bridge_history(history)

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
