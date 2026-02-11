#!/usr/bin/env python3
"""
DeFiLlama Protocol Watchdog — compares current TVL to last saved state and prints
ALERT lines when drop exceeds threshold, or HEARTBEAT_OK when all is quiet.
Supports total TVL (all networks combined) or per-chain TVL for every network on DefiLlama.
Uses the public DefiLlama API (no API key). Run from the skill root so paths resolve.
"""

import json
import os
import sys
import urllib.request

DEFILLAMA_PROTOCOLS_URL = "https://api.llama.fi/protocols"
# Paths relative to skill root (directory containing config.json and assets/)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
MEMORY_PATH = os.path.join(SKILL_ROOT, "assets", "last_tvl.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def load_last_tvl():
    if not os.path.exists(MEMORY_PATH):
        return {}
    with open(MEMORY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_last_tvl(data):
    assets_dir = os.path.dirname(MEMORY_PATH)
    os.makedirs(assets_dir, exist_ok=True)
    with open(MEMORY_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def fetch_protocols():
    req = urllib.request.Request(
        DEFILLAMA_PROTOCOLS_URL,
        headers={"User-Agent": "DefiLlama-Watchdog/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def get_protocol_by_slug(protocols, slug):
    """Return full protocol object or None."""
    for p in protocols:
        if p.get("slug") == slug:
            return p
    return None


def get_main_chain_keys(chain_tvls):
    """
    Return chain keys that represent networks (exclude sub-categories like
    'Ethereum-borrowed' so we don't double-count). DefiLlama uses plain
    chain names for main TVL and 'Chain-suffix' for breakdowns.
    """
    if not chain_tvls:
        return []
    return [k for k in chain_tvls if "-" not in k and isinstance(chain_tvls.get(k), (int, float))]


def run_check(json_output=False):
    config = load_config()
    watch_list = config.get("watch_list", [])
    threshold = float(config.get("threshold", 0.10))
    chains_config = config.get("chains")  # null = total only; "all" = every chain; [...] = specific chains
    last_tvl = load_last_tvl()

    if not watch_list:
        if json_output:
            print(json.dumps({"status": "ok", "alerts": [], "message": "No protocols in watch_list"}))
        else:
            print("HEARTBEAT_OK")
        return

    try:
        protocols = fetch_protocols()
    except Exception as e:
        print(f"Error fetching DefiLlama data: {e}", file=sys.stderr)
        sys.exit(1)

    alerts = []
    alerts_data = []
    current_state = {}
    per_chain = chains_config is not None

    for slug in watch_list:
        protocol = get_protocol_by_slug(protocols, slug)
        if protocol is None:
            print(f"Warning: protocol '{slug}' not found on DefiLlama (check slug)", file=sys.stderr)
            if slug in last_tvl:
                current_state[slug] = last_tvl[slug]
            continue

        chain_tvls = protocol.get("chainTvls") or {}
        total_tvl = float(protocol.get("tvl") or 0)

        if not per_chain:
            # Total TVL across all networks (current behavior)
            current_state[slug] = total_tvl
            prev = last_tvl.get(slug)
            if isinstance(prev, dict):
                prev = None  # old per-chain state, ignore
            if prev is not None and prev > 0:
                change = (total_tvl - prev) / prev
                if change <= -threshold:
                    pct = abs(change) * 100
                    display = slug.upper().replace("-", " ")
                    msg = f"ALERT: {display} TVL (all networks) dropped by {pct:.1f}% (threshold {threshold*100:.0f}%)."
                    alerts.append(msg)
                    alerts_data.append({"type": "tvl_drop", "protocol": slug, "change_pct": round(pct, 2), "message": msg})
            continue

        # Per-chain: support all networks or a subset
        if chains_config == "all":
            chains_to_watch = get_main_chain_keys(chain_tvls)
        elif isinstance(chains_config, list):
            chains_to_watch = [c for c in chains_config if c in chain_tvls]
        else:
            chains_to_watch = get_main_chain_keys(chain_tvls)

        prev_chain = last_tvl.get(slug)
        if isinstance(prev_chain, (int, float)):
            prev_chain = {}  # was total mode, no per-chain history
        prev_chain = prev_chain or {}

        current_chain = {}
        for chain in chains_to_watch:
            val = chain_tvls.get(chain)
            if val is None:
                continue
            try:
                current_chain[chain] = float(val)
            except (TypeError, ValueError):
                continue

        current_state[slug] = current_chain

        for chain, current_val in current_chain.items():
            prev_val = prev_chain.get(chain)
            if prev_val is None or prev_val <= 0:
                continue
            change = (current_val - prev_val) / prev_val
            if change <= -threshold:
                pct = abs(change) * 100
                display = slug.upper().replace("-", " ")
                msg = f"ALERT: {display} TVL on {chain} dropped by {pct:.1f}% (threshold {threshold*100:.0f}%)."
                alerts.append(msg)
                alerts_data.append({"type": "tvl_drop", "protocol": slug, "chain": chain, "change_pct": round(pct, 2), "message": msg})

    save_last_tvl(current_state)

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
