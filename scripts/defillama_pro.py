"""
DefiLlama Pro API — shared helper for Pro key and base URL.
Use this so scripts can support Pro features when the user has a key (env or config).

Env (preferred): DEFILLAMA_PRO_API_KEY or DEFILLAMA_API_KEY
Config: pro.api_key (optional; prefer env for security), pro.enabled, pro.features
"""

import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_ROOT = os.path.dirname(SCRIPT_DIR)
CONFIG_PATH = os.path.join(SKILL_ROOT, "config.json")
_ENV_LOADED = False


def _load_dotenv_if_available():
    """Load .env from skill root when python-dotenv is installed (optional)."""
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    _ENV_LOADED = True
    try:
        import dotenv
        env_path = os.path.join(SKILL_ROOT, ".env")
        if os.path.isfile(env_path):
            dotenv.load_dotenv(env_path)
    except ImportError:
        pass

FREE_BASE = "https://api.llama.fi"
PRO_BASE = "https://pro-api.llama.fi"


def _load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def get_pro_key(config=None):
    """
    Return the Pro API key if available, else None.
    Order: DEFILLAMA_PRO_API_KEY env, DEFILLAMA_API_KEY env, config.pro.api_key (if use_env_key is false or key not in env).
    Loads .env from skill root if python-dotenv is installed.
    """
    _load_dotenv_if_available()
    key = os.environ.get("DEFILLAMA_PRO_API_KEY") or os.environ.get("DEFILLAMA_API_KEY")
    if key:
        return key.strip() or None
    cfg = config if config is not None else _load_config()
    pro = cfg.get("pro") or {}
    if pro.get("use_env_key", True):
        return None
    return (pro.get("api_key") or "").strip() or None


def is_pro_enabled(config=None):
    """True if Pro section is enabled (user may still need to set key)."""
    cfg = config if config is not None else _load_config()
    return cfg.get("pro", {}).get("enabled", True)


def is_pro_feature_enabled(config, feature):
    """True if pro.enabled and pro.features[feature] (default True when enabled)."""
    cfg = config if config is not None else _load_config()
    pro = cfg.get("pro") or {}
    if not pro.get("enabled", True):
        return False
    features = pro.get("features") or {}
    return features.get(feature, True)


def pro_url(path, pro_key):
    """Build full Pro API URL with key in path (DefiLlama style: base/key/path)."""
    if not pro_key or not path:
        return None
    path = path if path.startswith("/") else "/" + path
    return f"{PRO_BASE}/{pro_key.strip()}{path}"
