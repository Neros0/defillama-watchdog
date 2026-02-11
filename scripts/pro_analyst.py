#!/usr/bin/env python3
"""
Pro Analyst — skeleton/template for DefiLlama Pro API features.
When the user has a Pro key (DEFILLAMA_PRO_API_KEY or DEFILLAMA_API_KEY, or config.pro.api_key),
this script demonstrates and runs Pro-only checks: token unlocks, inflows, (future: yield pools).

Without a key: prints a short notice and exits. With a key: runs example Pro calls so users
can extend or integrate into their workflow.
Run from skill root: python3 scripts/pro_analyst.py [--json]
"""

import json
import os
import sys
import urllib.request
import urllib.error

# Add scripts dir so we can import defillama_pro
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from defillama_pro import (
    FREE_BASE,
    PRO_BASE,
    get_pro_key,
    is_pro_enabled,
    is_pro_feature_enabled,
    pro_url,
)

SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def fetch_pro_endpoint(path, pro_key):
    """Fetch a Pro endpoint; path must start with / (e.g. /api/emissions)."""
    url = pro_url(path, pro_key)
    if not url:
        return None
    req = urllib.request.Request(url, headers={"User-Agent": "DefiLlama-Watchdog/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode())
    except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
        return None


def check_token_unlocks(pro_key, protocol_slug="aave", json_output=False):
    """Example Pro feature: fetch emission/unlock schedule for a protocol."""
    if not is_pro_feature_enabled(load_config(), "unlocks"):
        return []
    data = fetch_pro_endpoint(f"/api/emission/{protocol_slug}", pro_key)
    if data is None:
        if not json_output:
            print(f"PRO_NOTICE: Unlocks for {protocol_slug} unavailable (Pro endpoint may require key or returned error).")
        return []
    if not json_output:
        print(f"PRO_CHECK: {protocol_slug} unlock/emission schedule retrieved.")
    return [{"feature": "unlocks", "protocol": protocol_slug, "data_retrieved": True}]


def check_inflows_available(pro_key, protocol_slug="aave", json_output=False):
    """Example Pro feature: try inflows for a protocol (one timestamp)."""
    if not is_pro_feature_enabled(load_config(), "inflows"):
        return []
    import time
    ts = (int(time.time()) // 86400) * 86400 - 86400
    data = fetch_pro_endpoint(f"/api/inflows/{protocol_slug}/{ts}", pro_key)
    if data is None:
        if not json_output:
            print(f"PRO_NOTICE: Inflows for {protocol_slug} unavailable (Pro endpoint may require key or returned error).")
        return []
    if not json_output:
        print(f"PRO_CHECK: {protocol_slug} inflows data retrieved.")
    return [{"feature": "inflows", "protocol": protocol_slug, "data_retrieved": True}]


def run(json_output=False):
    config = load_config()
    if not is_pro_enabled(config):
        if json_output:
            print(json.dumps({"status": "ok", "pro_available": False, "message": "Pro section disabled in config"}))
        else:
            print("HEARTBEAT_OK (Pro disabled in config)")
        return

    pro_key = get_pro_key(config)
    if not pro_key:
        msg = (
            "PRO_NOTICE: DefiLlama Pro features (inflows, unlocks, yield_pools) require an API key. "
            "Set DEFILLAMA_PRO_API_KEY or DEFILLAMA_API_KEY in your environment, or pro.api_key in config.json. "
            "Get a key at https://defillama.com/subscription"
        )
        if json_output:
            print(json.dumps({"status": "ok", "pro_available": False, "message": msg}))
        else:
            print(msg)
        return

    results = []
    watch_list = config.get("watch_list") or ["aave-v3"]
    example_slug = watch_list[0].replace("-v3", "").replace("-v2", "") if watch_list else "aave"

    results.extend(check_token_unlocks(pro_key, example_slug, json_output))
    results.extend(check_inflows_available(pro_key, example_slug, json_output))

    if json_output:
        out = {"status": "ok", "pro_available": True, "checks": results}
        print(json.dumps(out))
    elif not results:
        print("HEARTBEAT_OK (Pro key set; no checks run or endpoints unavailable)")


if __name__ == "__main__":
    json_output = "--json" in sys.argv
    try:
        run(json_output=json_output)
    except Exception as e:
        if json_output:
            print(json.dumps({"status": "error", "message": str(e)}))
        else:
            print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
