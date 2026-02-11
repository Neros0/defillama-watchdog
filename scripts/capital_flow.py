#!/usr/bin/env python3
"""
Capital Flow Analyst — Rotation Radar and Stablecoin Sentiment.
- Rotation: detect cross-chain capital rotation by comparing 24h stablecoin supply
  changes per chain (e.g. Solana growing while Ethereum shrinking).
- Sentiment: total stablecoin supply change as risk-on/risk-off proxy (rising = risk-off,
  falling = risk-on).
Uses https://stablecoins.llama.fi/stablecoins (no API key). Run from skill root.
"""

import json
import os
import sys
import urllib.request

STABLECOINS_URL = "https://stablecoins.llama.fi/stablecoins"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
MEMORY_PATH = os.path.join(SKILL_ROOT, "assets", "last_capital_flow.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_last():
    if not os.path.exists(MEMORY_PATH):
        return {}
    with open(MEMORY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_last(data):
    assets_dir = os.path.dirname(MEMORY_PATH)
    os.makedirs(assets_dir, exist_ok=True)
    with open(MEMORY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def fetch_stablecoins():
    req = urllib.request.Request(
        STABLECOINS_URL,
        headers={"User-Agent": "DefiLlama-Watchdog/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def aggregate_stablecoin_supply_per_chain(pegged_assets):
    """Sum peggedUSD (current and prevDay) per chain across all stablecoins."""
    by_chain_current = {}
    by_chain_prev = {}
    for asset in pegged_assets:
        chain_circ = asset.get("chainCirculating") or {}
        for chain, data in chain_circ.items():
            if not isinstance(data, dict):
                continue
            cur = (data.get("current") or {}).get("peggedUSD") or 0
            prev = (data.get("circulatingPrevDay") or {}).get("peggedUSD") or 0
            try:
                cur, prev = float(cur), float(prev)
            except (TypeError, ValueError):
                continue
            by_chain_current[chain] = by_chain_current.get(chain, 0) + cur
            by_chain_prev[chain] = by_chain_prev.get(chain, 0) + prev
    return by_chain_current, by_chain_prev


def aggregate_total_stablecoin_supply(pegged_assets):
    """Total circulating and prevDay across all stablecoins."""
    total_cur = 0.0
    total_prev = 0.0
    for asset in pegged_assets:
        circ = asset.get("circulating") or {}
        prev = asset.get("circulatingPrevDay") or {}
        total_cur += float((circ.get("peggedUSD") or 0))
        total_prev += float((prev.get("peggedUSD") or 0))
    return total_cur, total_prev


def run_check(json_output=False):
    config = load_config()
    cap = config.get("capital_flow") or {}
    if not cap.get("enabled", True):
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "Capital flow disabled"}))
        else:
            print("HEARTBEAT_OK")
        return

    rotation_chains = cap.get("rotation_chains") or [
        "Ethereum", "Solana", "Arbitrum", "Base", "BSC", "Polygon", "Avalanche"
    ]
    rotation_threshold_pct = float(cap.get("rotation_threshold_pct") or 1.0)  # e.g. 1% diff
    sentiment_threshold_pct = float(cap.get("sentiment_threshold_pct") or 0.5)  # report if |change| > this

    try:
        data = fetch_stablecoins()
    except Exception as e:
        print(f"Error fetching stablecoins: {e}", file=sys.stderr)
        sys.exit(1)

    pegged = data.get("peggedAssets") or []
    by_chain_cur, by_chain_prev = aggregate_stablecoin_supply_per_chain(pegged)
    total_cur, total_prev = aggregate_total_stablecoin_supply(pegged)

    alerts = []
    alerts_data = []
    state = {"by_chain": {}, "total_prev": total_prev, "total_cur": total_cur}

    # ---- Rotation Radar: chain A growing, chain B shrinking ---- 
    chain_changes = {}
    for ch in rotation_chains:
        cur = by_chain_cur.get(ch) or 0
        prev = by_chain_prev.get(ch) or 0
        state["by_chain"][ch] = cur
        if prev > 0:
            chain_changes[ch] = (cur - prev) / prev
        else:
            chain_changes[ch] = 0.0

    # Alert if any chain grew > threshold and another shrank > threshold
    grown = [(ch, pct) for ch, pct in chain_changes.items() if pct >= rotation_threshold_pct / 100]
    shrunk = [(ch, pct) for ch, pct in chain_changes.items() if pct <= -rotation_threshold_pct / 100]
    if grown and shrunk:
        g_ch, g_pct = max(grown, key=lambda x: x[1])
        s_ch, s_pct = min(shrunk, key=lambda x: x[1])
        msg = (
            f"ROTATION: Stablecoin supply on {g_ch} grew {g_pct*100:.2f}% (24h) while {s_ch} shrank {abs(s_pct)*100:.2f}%. "
            f"Capital may be rotating toward {g_ch}."
        )
        alerts.append(msg)
        alerts_data.append({"type": "rotation", "chain_grew": g_ch, "chain_shrunk": s_ch, "message": msg})

    # ---- Sentiment: total stablecoin supply change (risk-off = rising, risk-on = falling) ----
    if total_prev > 0:
        total_change_pct = (total_cur - total_prev) / total_prev
        state["total_change_pct_24h"] = total_change_pct
        if abs(total_change_pct) >= sentiment_threshold_pct / 100:
            direction = "rising" if total_change_pct > 0 else "falling"
            tone = "risk-off (more cash in stables)" if total_change_pct > 0 else "risk-on (stables moving to alts)"
            msg = f"SENTIMENT: Total stablecoin supply {direction} {abs(total_change_pct)*100:.2f}% (24h) — {tone}."
            alerts.append(msg)
            alerts_data.append({"type": "sentiment", "direction": direction, "change_pct_24h": round(total_change_pct * 100, 2), "message": msg})

    save_last(state)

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
    run_check(json_output=json_out)
