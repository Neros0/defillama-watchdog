# Contributing to DeFiLlama Protocol Watchdog (DeFi Guardian)

Thanks for considering contributing. This document explains how to add new guard scripts, keep the codebase consistent, and test changes.

## Code standards

- **Python:** Follow [PEP 8](https://peps.python.org/pep-0008/) (style). We use the standard library by default; add dependencies only when necessary and document them in `requirements.txt`.
- **Scripts:** All guard scripts live in `scripts/`, run from the **skill root** (the directory containing `config.json` and `SKILL.md`). Use paths relative to skill root via `SCRIPT_DIR` / `SKILL_ROOT` (see existing scripts).
- **Output:** Guard scripts print **signal lines** that the agent parses: `ALERT:`, `HEARTBEAT_OK`, `EMERGENCY:`, `ROTATION:`, `SENTIMENT:`, `BRIDGE_SURGE:`, `DUMP_RISK:`, `BULLISH_DIVERGENCE:`, `VALUE:`. Support `--json` for machine-readable output when possible.
- **Config:** New features should be gated by a section in `config.json` (e.g. `"my_guard": { "enabled": true }`) so users can turn them off.

## Adding a new guard script

1. **Create the script** in `scripts/`, e.g. `scripts/my_guard.py`.
   - Load `config.json` from skill root; read any state from `assets/` if needed.
   - Print one or more signal lines (`SIGNAL_NAME: ...` or `HEARTBEAT_OK`).
   - Optionally support `--json` (e.g. print a single JSON object with `status`, `alerts`, `message`).

2. **Wire it into the Execution Policy:**
   - **SKILL.md:** Add a row to the Tools table and to the Execution Policy (cheat sheet) table so the agent knows when to run it and what to do with the output.
   - **full_briefing.py:** Add the script to the chain in `main()` and gate it with a config check (e.g. `if enabled("my_guard"): run_script("my_guard.py", ...)`).

3. **Document:** Add a row to the "What’s in this repo" table in README.md and to the "Project structure and file usage" table in SKILL.md. If the script needs a new config section or env var, document it in README and `.env.example`.

## Testing alerts locally (without waiting for real moves)

1. **TVL alert:** Run `python3 scripts/watchdog.py` once to create `assets/last_tvl.json`. Edit that file and **increase** one protocol’s TVL value (e.g. double it). Run `watchdog.py` again—you should see `ALERT: ...`.
2. **Other scripts:** Use similar “tweak last state then re-run” patterns where the script reads from `assets/`. For scripts that only hit the API, run them and confirm they print the expected signal or `HEARTBEAT_OK`.
3. **Full briefing:** Run `python3 scripts/full_briefing.py` from the repo root and confirm all enabled scripts run in order and output is readable.

## Pull requests

- Keep changes focused (one feature or fix per PR when possible).
- Ensure `python3 scripts/init_skill.py` and `python3 scripts/full_briefing.py` still run from the repo root (CI runs `init_skill.py`).
- Update CHANGELOG.md under `[Unreleased]` for user-visible changes.
- If your contribution adds a new environment variable, add it to `.env.example` with a clear description; never commit your own `.env` file.

## Questions

Open an issue for bugs, feature ideas, or docs improvements. For security-sensitive issues (e.g. credential handling), prefer a private channel if the project provides one.
