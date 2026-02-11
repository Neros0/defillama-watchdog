#!/usr/bin/env bash
# Prepare the environment for the DefiLlama Watchdog skill.
# Run from the skill root: bash scripts/setup.sh

set -e
SKILL_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SKILL_ROOT"

echo "DefiLlama Watchdog — environment setup"
echo "======================================="

# Optional: create virtualenv if you prefer isolated deps
# python3 -m venv .venv && source .venv/bin/activate  # Linux/macOS
# python3 -m venv .venv && .venv\\Scripts\\activate   # Windows

if [ -f "requirements.txt" ]; then
  echo "Installing Python dependencies from requirements.txt..."
  python3 -m pip install -q -r requirements.txt 2>/dev/null || true
fi

echo "Creating assets directory if missing..."
mkdir -p assets

if [ ! -f ".env" ] && [ -f ".env.example" ]; then
  cp .env.example .env
  echo "Created .env from .env.example. Add your DEFILLAMA_PRO_API_KEY there if you use Pro features."
fi

if [ ! -f "assets/portfolio.json" ] && [ -f "assets/portfolio.json.example" ]; then
  echo "Tip: Copy assets/portfolio.json.example to assets/portfolio.json to enable hacks-vs-portfolio and unlock alerts."
fi

echo "Setup complete. Run scripts via: python3 scripts/watchdog.py (and similar)."
