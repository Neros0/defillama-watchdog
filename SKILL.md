---
name: defillama-watchdog
description: Proactively monitors DeFi protocols (TVL drops), capital rotation across chains, and stablecoin sentiment. Use when the user wants to watch protocols 24/7, get rotation/sentiment alerts, or a single "DeFi briefing" (safety + macro).
version: 1.0.0
author: defillama-watchdog
license: MIT
tags:
  - defi
  - defillama
  - tvl
  - alerts
  - monitoring
requires:
  - network
# Execution Policy: tells OpenClaw/agents they may run these scripts (skills.sh / OpenClaw 2026)
allowed-tools:
  - Bash(python3 scripts/watchdog.py)
  - Bash(python3 scripts/capital_flow.py)
  - Bash(python3 scripts/bridge_monitor.py)
  - Bash(python3 scripts/metrics_guard.py)
  - Bash(python3 scripts/true_growth.py)
  - Bash(python3 scripts/unlocks_monitor.py)
  - Bash(python3 scripts/revenue_guard.py)
  - Bash(python3 scripts/full_briefing.py)
---

# DeFiLlama Protocol Watchdog (DeFi Guardian)

## Overview

You are a **DeFi Guardian**: a proactive risk analyst that monitors protocol TVL and alerts the user only when something matters. You use DeFiLlama data as the "sensor" and deliver peace of mind—no dashboards to refresh, no missed hacks or bank runs.

This skill is for **proactive monitoring**. It runs on a schedule (e.g. every 30 minutes) and **pushes** alerts to the user's channel (Telegram, WhatsApp, etc.) when thresholds are breached. It does not replace one-off "what is X's TVL?" questions—use normal DeFiLlama lookups for those.

This skill bundles **instructions (SKILL.md) + executable scripts (scripts/) + JSON state (config.json, assets/)**. That is the standard [Agent Skills](https://agentskills.io) pattern: skills can and should include runnable code and state so the agent has domain-specific tools, not just text. Top skills on [skills.sh](https://skills.sh) use the same architecture (e.g. scripts + JSON for state).

**Do I need OpenClaw?** No. The scripts run as standalone Python; OpenClaw (or any agent) is the *delivery vehicle* that runs them and sends alerts. Without an agent, the user runs the scripts manually or via cron/run_schedule and wires output to their own notifications. See README "Do I need OpenClaw?" for the full comparison.

## When to Use

- User says they want to "watch", "track", "alert me if", or "monitor" specific protocols or "top N" protocols.
- User asks to "set up DeFiLlama alerts" or "notify me when TVL drops".
- User wants a "morning briefing" or "risk check" for protocols they care about.
- **Do not** invoke for ad-hoc questions like "what is Aave's TVL?"—answer those with a single lookup; reserve this skill for ongoing watchlists and automated checks.

## Tools (scripts as agent tools)

These are the executable tools the agent runs from the skill root. Use `--json` when you need to parse output programmatically.

| Tool | Command | Description |
|------|---------|-------------|
| **tvl_check** | `python3 scripts/watchdog.py` | Compares current TVL to `assets/last_tvl.json`; prints ALERT or HEARTBEAT_OK. |
| **rotation_check** | `python3 scripts/capital_flow.py` | Stablecoin rotation + sentiment; prints ROTATION:, SENTIMENT:, or HEARTBEAT_OK. |
| **bridge_check** | `python3 scripts/bridge_monitor.py` | 24h bridge volume vs 7-day average; BRIDGE_SURGE or HEARTBEAT_OK. |
| **hacks_check** | `python3 scripts/metrics_guard.py` | Portfolio vs Recent Hacks; EMERGENCY or HEARTBEAT_OK. Needs `assets/portfolio.json`. |
| **inflows_check** | `python3 scripts/true_growth.py` | TVL down but USD inflows up → BULLISH_DIVERGENCE. May need Pro key. |
| **unlocks_check** | `python3 scripts/unlocks_monitor.py` | Portfolio vs upcoming unlocks → DUMP_RISK. May need Pro key. |
| **revenue_check** | `python3 scripts/revenue_guard.py` | Fees/revenue growth → VALUE signal. |
| **full_briefing** | `python3 scripts/full_briefing.py` | One-shot "Security Audit": runs the full Execution Policy chain (tvl → rotation → hacks → optional bridge, inflows, unlocks, revenue) per config; agent synthesizes output. |

### Hand-off and risk chaining (exact sequence when risk is detected)

When any tool reports a **risk signal** (ALERT, EMERGENCY, ROTATION, SENTIMENT, BRIDGE_SURGE, DUMP_RISK, etc.), **chain the tools** and **synthesize** instead of reporting one line in isolation. Follow this sequence so the agent knows exactly how to combine them.

**1. Primary risk (TVL or hacks)**  
- Run **tvl_check** first (routine) or because the user asked for a check.  
- If **tvl_check** prints one or more `ALERT:` lines → continue to step 2.  
- If **tvl_check** prints `HEARTBEAT_OK` and the user did not ask for a full briefing → you may stop unless another trigger (e.g. "any hacks?") applies.  
- If the user asked "any hacks?" or "portfolio at risk?", run **hacks_check**. If it prints `EMERGENCY:` → treat as highest priority and continue to step 2 to add context.

**2. Macro context (always when TVL ALERT)**  
- Run **rotation_check**. Use the output to decide:  
  - **ROTATION:** Money moving between chains (e.g. toward Solana) → suggests a **sector/chain move**, not necessarily protocol-specific.  
  - **SENTIMENT:** Risk-on vs risk-off (stablecoin supply up/down) → helps explain whether the drop is fear-driven or capital reallocation.  
  - **HEARTBEAT_OK:** No rotation/sentiment flag → drop may be **protocol-specific** (outflows, hack, or news).  
- If rotation points to a **specific chain** (e.g. "rotating toward Solana") and you want to confirm "hot chain" inflow, run **bridge_check**. If `BRIDGE_SURGE:` for that chain, mention it (e.g. "Bridge volume into Solana is 2.5× the 7-day average—supports rotation story.").

**3. Portfolio safety (when portfolio exists)**  
- If `assets/portfolio.json` exists: run **hacks_check**.  
  - **EMERGENCY:** A protocol in the user's portfolio is in Recent Hacks → lead with this and recommend they check positions.  
  - **HEARTBEAT_OK:** No portfolio overlap with hacks → say so in the summary (e.g. "No protocols in your portfolio in Recent Hacks.").

**4. Optional depth (when it helps explain the move)**  
- If the **alerting protocol** is in the user's portfolio (or watch list) and you want to enrich the story:  
  - **unlocks_check** → DUMP_RISK means a large unlock soon; can explain sell-side pressure.  
  - **inflows_check** → BULLISH_DIVERGENCE means TVL down but inflows up; suggest "smart money" may be buying the dip.  
  - **revenue_check** → VALUE means fees/revenue up; can mention sustainability vs pure TVL.  
- Run only those that are enabled in `config.json` and that you can run (Pro key for inflows/unlocks if required). Do not block the summary on these; use them when available to add one line of context.

**5. Synthesize and relate (think for yourself)**  
- Combine all outputs into **one short narrative** (2–5 sentences) that:  
  - States the **primary finding** (e.g. "Aave TVL down 12% since last check.").  
  - **Relates** it to macro and safety: rotation (sector vs protocol-specific?), hacks (portfolio safe or EMERGENCY?), bridge (hot chain?), unlocks/inflows/revenue if you ran them.  
  - **Interprets** what it likely means (e.g. "Capital rotating toward Solana suggests a broader move; not necessarily Aave-specific." or "No rotation flag and no hack in your portfolio—worth checking Aave governance or news for protocol-specific outflows.").  
- **Add any other context you have**: If you have access to search, news, or protocol metadata, and it helps explain the move (e.g. "There was a large unlock yesterday" or "Recent news of [X] may be relevant"), add one sentence. Do not invent facts; only relate what the tools or your other capabilities actually found.  
- Deliver this summary to the user's preferred channel (Telegram, WhatsApp, etc.) if configured; otherwise present it in chat.

**6. No risk (HEARTBEAT_OK everywhere)**  
- If the user explicitly asked for a "briefing" or "status": say something like "All clear: TVL within threshold, no rotation or sentiment alert, no portfolio protocols in Recent Hacks."  
- If this was a scheduled run with no alerts: remain silent unless the user asked for status.

**Execution Policy (DeFi Watchdog Cheat Sheet)**

In the OpenClaw (2026) and Agent Skills standards, this mapping is the **Execution Policy**: the table the agent's internal monologue uses to decide which tool to run next when it sees a keyword in a script's output. When an agent sees ALERT or EMERGENCY (etc.), it consults this table as its primary instruction set. This gives **deterministic reasoning** (no guessing), **narrative synthesis** (human-readable story at the end), and **efficiency** (HEARTBEAT_OK → stay silent to avoid notification fatigue).

| If tool returns... | Signal meaning | RUN NEXT (the chain) | THEN (the synthesis) |
|--------------------|----------------|----------------------|------------------------|
| **ALERT:** | TVL drop detected | rotation_check → hacks_check (if portfolio exists) | Explain if it's a market move or a specific protocol risk. |
| **EMERGENCY:** | Active hack found | rotation_check → tvl_check | Direct delivery. State the exploit immediately; add context after. |
| **ROTATION:** | Capital is moving | bridge_check (if chain named) | Summarize where the "smart money" is moving today. |
| **SENTIMENT:** | Stablecoin shift | Optional full_briefing | Describe the overall risk appetite (Risk-On / Risk-Off). |
| **BRIDGE_SURGE:** | Chain heat up | tvl_check (on that chain if relevant) | Identify "Hot Chains" before they trend on social. |
| **DUMP_RISK:** | Incoming supply | hacks_check → inflows_check | Warn of sell-pressure; check if users are already exiting. |
| **BULLISH_DIVERGENCE:** | Positive divergence | revenue_check | Highlight protocols with growth backed by real fees. |
| **VALUE:** | Fees/revenue up | — | Summarize sustainability signal; deliver. |
| **HEARTBEAT_OK** | System healthy | None (stop) | Stay silent unless a full_briefing was requested. |

**Routine order (scheduled run or "Security Audit"):** Run **full_briefing** (or tvl_check first): if ALERT, follow the ALERT row; else if user asked for full briefing/status, run the full chain and report "All clear" or synthesize.

## Project structure and file usage

The skill root is the folder that contains `config.json` and `SKILL.md`. All paths below are relative to that root. Use this map to know which files to read or run.

| Location | Purpose | When to use |
|----------|---------|-------------|
| **Root** | | |
| `config.json` | Watch list, threshold, chains, and all feature toggles (`capital_flow`, `bridge`, `pro`, `true_growth`, `unlocks_monitor`, `revenue_guard`, `metrics_guard`). | Read when the user changes settings or when you need to know what is enabled. Do not edit unless the user asks to change config. |
| `.env` | User's Pro API key (optional). Not committed; see `.env.example` for the template. | Not for you to read; scripts load it. If the user asks how to add a key, point them to copy `.env.example` to `.env` and set `DEFILLAMA_PRO_API_KEY`. |
| **assets/** | Persistent state and optional user data. Created by `setup.sh` or scripts if missing. | |
| `assets/portfolio.json` | User's list of protocols by DefiLlama id (for hacks and unlocks). Optional. | Required only for `metrics_guard.py` (EMERGENCY) and `unlocks_monitor.py` (DUMP_RISK). If missing, tell the user to copy `assets/portfolio.json.example` and add their protocol ids. |
| `assets/portfolio.json.example` | Template for `portfolio.json`. | Read or show when the user needs to set up their portfolio. |
| `assets/last_tvl.json` | Previous TVL snapshot (written by `watchdog.py`). | Do not edit; used by `watchdog.py` for comparison. |
| `assets/last_capital_flow.json` | Previous capital flow state (written by `capital_flow.py`). | Do not edit. |
| `assets/last_bridge_data.json` | 7-day bridge volume history (written by `bridge_monitor.py`). | Do not edit. |
| **scripts/** | Run from skill root: `python3 scripts/<name>.py` (or `python3 <skill_root>/scripts/<name>.py` if skill is in a workspace). Scripts resolve the skill root via their own path (`SKILL_ROOT` = parent of `scripts/`), so they work when the skill is installed anywhere (e.g. `npx skills add` → clone into `~/.openclaw/skills/` or similar). Add `--json` for machine-readable output. | |
| `scripts/setup.sh` | Creates `assets/`, optionally installs deps. Run once for first-time setup. | When the user says "set up" or "initialize" the skill. |
| `scripts/init_skill.py` | First-run: ensures `assets/`, checks for portfolio, dry-runs DefiLlama API. | Alternative to `setup.sh`; run when user wants to verify the environment. |
| `scripts/watchdog.py` | TVL drop alerts. Reads `config.json` + `assets/last_tvl.json`; writes `assets/last_tvl.json`. | When the user wants a TVL check, "run watchdog," or a manual/periodic check. |
| `scripts/capital_flow.py` | Rotation + sentiment. Reads `config.json` + `assets/last_capital_flow.json`; writes it. | When the user asks about rotation, sentiment, or "capital flow." |
| `scripts/bridge_monitor.py` | Bridge surge. Reads `config.json` + `assets/last_bridge_data.json`; writes it. | When the user asks about "bridge surge" or "hot chain." |
| `scripts/metrics_guard.py` | Hacks vs portfolio. Reads `config.json` + `assets/portfolio.json`. | When the user asks "any hacks?" or "metrics guard" or "portfolio at risk." |
| `scripts/true_growth.py` | Bullish divergence (inflows vs TVL). Reads `config.json`. May need Pro key. | When the user asks about "inflows," "smart money," or "true growth." |
| `scripts/unlocks_monitor.py` | Unlock risk. Reads `config.json` + `assets/portfolio.json`. May need Pro key. | When the user asks about "unlocks," "dump watch," or "vesting." |
| `scripts/revenue_guard.py` | Fees/revenue growth (VALUE signal). Reads `config.json`. | When the user asks about "revenue," "fees," or "value signal." |
| `scripts/pro_analyst.py` | Pro skeleton: verifies Pro key and runs example Pro calls. | When the user wants to "test Pro" or "verify API key." Without key it prints a notice. |
| `scripts/run_schedule.py` | Runs all alert scripts in a loop every N minutes. | When the user wants to "run more often" without OpenClaw heartbeat (e.g. `--minutes 10`). |
| `scripts/full_briefing.py` | One-shot full chain (tvl → rotation → hacks → bridge → inflows → unlocks → revenue) per config. | When the user asks for "Security Audit", "full briefing", or "run all checks"; agent synthesizes output per Execution Policy. |
| `scripts/defillama_pro.py` | Shared helper (key loading, Pro URL). Used by other scripts; do not run directly. | — |

**Summary:** Root = metadata and config. `assets/` = state and optional portfolio (do not commit). `scripts/` = run the relevant script for the user's intent; read `config.json` when you need current settings.

## Capability: Capital Flow Analyst

In addition to protocol TVL monitoring, this skill can act as a **Capital Flow Analyst**:

- **Rotation Radar**: Detect cross-chain capital rotation by monitoring 24h stablecoin supply changes per chain. When one chain's stablecoin supply grows above a threshold and another's shrinks, the agent alerts (e.g. "Capital may be rotating toward Solana").
- **Stablecoin sentiment**: Total stablecoin supply change (24h) as a risk-on/risk-off proxy—rising supply suggests risk-off (money moving to stables), falling suggests risk-on (stables moving to alts). The agent can give a one-line "Market Sentiment" when the move exceeds the configured threshold.
- **Bridge surges**: Run `python3 scripts/bridge_monitor.py` to compare current 24h bridge volume per chain to a 7-day average; when a chain's volume exceeds `bridge.surge_multiplier` times the average, the script prints `BRIDGE_SURGE: ...` (potential "hot chain"). Uses DefiLlama Bridge API (`get/bridges/bridgevolume/{chain}`); if the API returns 404, the script exits gracefully until the endpoint is available.

This gives users a **single pane of glass**: Safety (TVL/hacks), Portfolio (yields), and Macro (rotation/sentiment) from one skill.

## Monitoring Strategies (Dynamic Data)

Focus on **dynamic metrics** that change frequently and represent high risk or high opportunity:

1. **Safety First (Yield & Risk Guard)** — *Implemented*
   - Check DefiLlama **Hacks** every run (or every 15m on heartbeat).
   - Cross-reference with the user's **portfolio** (`assets/portfolio.json`). If a protocol in the portfolio appears in Recent Hacks within the lookback window (e.g. 7 days), send an **EMERGENCY** alert.
   - Run: `python3 scripts/metrics_guard.py`. Portfolio format: list of `{"id": "DefiLlamaProtocolId", "name": "Display Name"}`. Get protocol ids from [DefiLlama Protocols](https://defillama.com/protocols) or the API.

2. **Smart Money (True Growth)** — *Implemented*
   - Run: `python3 scripts/true_growth.py`. Compares **USD Inflows** (DefiLlama `/api/inflows/{protocol}/{timestamp}`) vs TVL change. If TVL change is negative but net USD inflow is positive, prints **BULLISH_DIVERGENCE** (organic growth despite price drop). Config: `true_growth.enabled`. Inflows may require DefiLlama Pro API key (`DEFILLAMA_PRO_API_KEY` or `true_growth.pro_api_key`). Supports `--json`.

3. **Sell-Side (Dump Watch)** — *Implemented*
   - Run: `python3 scripts/unlocks_monitor.py`. Cross-references `assets/portfolio.json` with DefiLlama **Unlocks** (`/api/emissions`). If an unlock **> supply_threshold_pct** (default 1%) of circulating supply is in the next **next_hours** (default 72), prints **DUMP_RISK**. Config: `unlocks_monitor.enabled`, `next_hours`, `supply_threshold_pct`. Emissions API may require Pro key. Supports `--json`.

4. **Revenue/Fee Ratio (Sustainability)** — *Implemented*
   - Run: `python3 scripts/revenue_guard.py`. Uses DefiLlama **GET /summary/fees/{protocol}**. When a protocol's fees/revenue **change_1d** exceeds `revenue_change_threshold_pct` (default 10%), prints **VALUE** (revenue growing—potential P/S improvement). Config: `revenue_guard.enabled`, `revenue_change_threshold_pct`, optional `protocols` (defaults to `watch_list`), `dataType` (dailyFees | dailyRevenue | dailyHoldersRevenue). Supports `--json`.

**Why this works:** LlamaAI can answer "What are the top fees?" but this skill tells the user: "A protocol in your portfolio was just listed in Hacks," or (when implemented) "A large token unlock is coming Friday for your ARB." That is the **Portfolio Bodyguard** gap.

## Instructions

### 1. Running a check

When the user asks for a manual check, or when the heartbeat runs:

1. **First-run (optional):** Run `bash scripts/setup.sh` or `python3 scripts/init_skill.py` to create `assets/`, check for `portfolio.json`, and verify DefiLlama API connectivity.
2. Run the watchdog script from the skill root:
   ```bash
   python3 scripts/watchdog.py
   ```
   Or if the skill is installed in a workspace: `python3 <skill_root>/scripts/watchdog.py`
   Add `--json` to get structured output for agents: `{"status":"ok","alerts":[...],"message":"..."}`.

2. The script reads `config.json` (watch list and threshold) and `assets/last_tvl.json` (previous TVL state). It fetches current TVL from the DeFiLlama API, compares, and writes updated state back.

3. **If the script prints one or more lines starting with `ALERT:`**
   - Follow the **Hand-off and risk chaining** sequence in the Tools section: run **rotation_check**, then **hacks_check** if portfolio exists, optionally **bridge_check** / **unlocks_check** / **inflows_check** / **revenue_check** when useful. Synthesize all outputs into one narrative and add any extra context you can find (e.g. recent news) that helps explain the move.
   - Deliver the summary to the user's preferred channel (e.g. Telegram) if configured; do not dump raw numbers—explain what it means.

4. **If the script prints `HEARTBEAT_OK`**
   - If the user explicitly asked for status: say something like "All watched protocols are within normal range."
   - Otherwise remain silent (no need to report "all clear" unless asked).

5. **Capital flow check** (optional, for rotation/sentiment): Run from the skill root:
   ```bash
   python3 scripts/capital_flow.py
   ```
   - If it prints lines starting with `ROTATION:` or `SENTIMENT:`, summarize for the user (e.g. "Stablecoin supply is rotating toward Solana vs Ethereum" or "Stablecoin supply up 1% — risk-off tone").
   - Config: `config.json` → `capital_flow.enabled`, `rotation_chains`, `rotation_threshold_pct`, `sentiment_threshold_pct`. Use chain names as in DefiLlama/stablecoins data (e.g. "Ethereum", "Solana", "OP Mainnet").

6. **Bridge surge (hot chain):** Run `python3 scripts/bridge_monitor.py`. Compares 24h bridge volume per chain to 7-day average; prints `BRIDGE_SURGE: ...` when volume exceeds `config.bridge.surge_multiplier` (default 2.0). Optional `DEFILLAMA_PRO_API_KEY` or `bridge.pro_api_key` if free endpoint returns 404. Config: `bridge.enabled`, `bridge.chains`, `bridge.surge_multiplier`. Supports `--json`.
7. **True growth (BULLISH_DIVERGENCE):** Run `python3 scripts/true_growth.py` when user wants "smart money" or "inflows vs TVL" check. Prints when TVL is down but USD inflows are positive. May require Pro key for inflows API.
8. **Unlocks (DUMP_RISK):** Run `python3 scripts/unlocks_monitor.py` when user wants "unlock risk" or "dump watch." Requires `assets/portfolio.json`. May require Pro key for emissions API.
9. **Revenue guard (VALUE):** Run `python3 scripts/revenue_guard.py` for fees/revenue growth signals. Uses free `/summary/fees/{protocol}`.
10. **Metrics guard (Hacks vs portfolio)** — Safety First strategy:
   ```bash
   python3 scripts/metrics_guard.py
   ```
   - User must have `assets/portfolio.json` (copy from `assets/portfolio.json.example`). List protocols by DefiLlama **protocol id** (e.g. `{"id": "1599", "name": "Aave V3"}`). If any protocol in the portfolio appears in DefiLlama Recent Hacks within `metrics_guard.hacks_lookback_days` (default 7), the script prints `EMERGENCY: ...`. Treat as urgent and deliver to the user's channel immediately.
   - If the script prints `HEARTBEAT_OK`, no portfolio match in recent hacks. Supports `--json`.

**Pro API key (skeleton):** Most features (TVL, capital flow, hacks, fees, revenue guard) need **no API key**—they use the free DefiLlama API. A Pro key is only needed for: **inflows** (true_growth), **unlocks** (unlocks_monitor), and sometimes **bridge** when the free endpoint 404s. If the user asks "how do I get the DefiLlama API key?" or "my .env is empty": (1) Clarify that **no key is required** for normal use (watchdog, capital flow, hacks, fees). (2) For Pro features: get a key from [DefiLlama Subscription](https://defillama.com/subscription) → subscribe → key in account dashboard (API/Settings) → add to `.env` as `DEFILLAMA_PRO_API_KEY=...` (see `.env.example`). Pro features use a shared key: set `DEFILLAMA_PRO_API_KEY` or `DEFILLAMA_API_KEY` in env, or `pro.api_key` in config with `pro.use_env_key: false`. Verify with `python3 scripts/pro_analyst.py`.

### 2. User preferences (config)

- **High risk**: Alert on TVL drop **≥ 5%** in one period.
- **Standard**: Alert on TVL drop **≥ 10%** in one period.
- **Low sensitivity**: Alert on TVL drop **≥ 15%** in one period.

If the user says they want "stricter" or "more sensitive" alerts, suggest lowering the threshold in `config.json` (e.g. from 0.10 to 0.05). If they want fewer alerts, suggest raising it (e.g. 0.15 or 0.20).

**Networks (chains):** DefiLlama includes every network it tracks (Ethereum, Arbitrum, Base, Solana, etc.). By default the skill watches **total TVL** (all networks combined). To watch **per-network** TVL (e.g. alert if Aave on Arbitrum drops 10%):
- Set `"chains": "all"` in `config.json` to monitor each network separately (alerts will name the chain, e.g. "AAVE V3 TVL on Arbitrum dropped by 12%").
- Or set `"chains": ["Ethereum", "Arbitrum", "Base"]` to only watch those networks. Omit `chains` or set to `null` to keep total-TV-only behavior.

### 3. Safe protocol guidance

When the user asks about "safe" or "risky" protocols, do not rely on TVL alone. If you have access to protocol metadata (e.g. from DeFiLlama or MCP):

- Prefer protocols with **audits** and **insurance** where available.
- If a protocol has high TVL but no audit/insurance, say so and recommend extra caution.
- Use this skill for **ongoing monitoring**; use general DeFiLlama lookups for one-off safety checks.

## Output Format

- **On alert**: Short, clear summary (1–3 sentences) + optional "I've sent this to your Telegram" if you did.
- **On HEARTBEAT_OK**: Only respond if the user asked for status; otherwise no output.
- **On script error**: Tell the user the check failed and suggest running `python3 scripts/watchdog.py` manually to see the error.

## Examples

### User: "Alert me if Aave or Uniswap lose more than 10% TVL."

- Ensure `config.json` has `watch_list` including `aave-v3` and `uniswap` (use DefiLlama slugs) and `threshold: 0.10`.
- Explain that the watchdog will run on the next heartbeat and will message them only when that threshold is breached.

### User: "Run a manual check of my DeFiLlama watchdog."

- Run `python3 scripts/watchdog.py`.
- If ALERT lines: summarize and offer to send to their channel.
- If HEARTBEAT_OK: "All watched protocols are within your set threshold."

### User: "Run a Security Audit." / "Full briefing." / "Run all checks."

- Run `python3 scripts/full_briefing.py` (or run the full chain manually). It executes tvl → rotation → hacks → bridge → inflows → unlocks → revenue per config.
- Synthesize all output into one narrative using the Execution Policy table (e.g. "All clear: TVL within threshold, no rotation alert, no portfolio protocols in Recent Hacks." or list any ALERT/EMERGENCY/ROTATION/DUMP_RISK/etc. and what they mean).
- Deliver to the user's channel if configured, or present in chat.

### User: "Any capital rotation or sentiment update?"

- Run `python3 scripts/capital_flow.py`. Summarize any ROTATION or SENTIMENT lines; if HEARTBEAT_OK, say "No significant rotation or sentiment move in the last 24h."

### User: "Check if any of my protocols were hacked." / "Run my metrics guard."

- Run `python3 scripts/metrics_guard.py`. If EMERGENCY: deliver immediately and suggest they check DefiLlama Hacks and secure their position. If HEARTBEAT_OK: "No protocols in your portfolio appear in Recent Hacks (last 7 days)." If they don't have `assets/portfolio.json`, explain how to add it (copy from portfolio.json.example, use DefiLlama protocol ids).

### User: "Why did I get an alert?"

- Run the script once to get current state, then explain: "You got an alert because [protocol] TVL dropped [X]% since the last check, which is above your [Y]% threshold."

### User: "Any bullish divergence or smart money signal?" / "Check inflows vs TVL."

- Run `python3 scripts/true_growth.py`. Summarize any `BULLISH_DIVERGENCE` lines (TVL down but USD inflows positive). If no output or HEARTBEAT_OK, inflows API may need a Pro key.

### User: "Any unlock risk in my portfolio?" / "Dump watch."

- Run `python3 scripts/unlocks_monitor.py`. Summarize any `DUMP_RISK` lines (unlock > threshold in next 72h). Requires `assets/portfolio.json`.

### User: "Any value signal from fees?" / "Revenue guard."

- Run `python3 scripts/revenue_guard.py`. Summarize any `VALUE` lines (fees/revenue up > threshold).

## Notes

- Protocol identifiers in `config.json` must be DeFiLlama **slugs** (e.g. `aave-v3`, `lido`, `uniswap`). You can look up slugs on [DefiLlama](https://defillama.com/protocols).
- The TVL script uses the public DefiLlama API (`https://api.llama.fi/protocols`). The capital flow script uses `https://stablecoins.llama.fi/stablecoins`. No API key required.
- For Telegram (or other) delivery, the **agent** sends the message using its channel tools; this skill only produces the alert text and runs the check. Do not hardcode Telegram tokens in the skill.
- **Bridge volume surges:** Implemented in `scripts/bridge_monitor.py` (compares 24h volume to 7-day average, prints `BRIDGE_SURGE` when a chain spikes). The DefiLlama endpoint `https://api.llama.fi/bridges/bridgevolume/{chain}` may return 404 until the API is enabled; the script handles that gracefully.
- **Hacks vs portfolio**: Uses `https://api.llama.fi/hacks`. Add `assets/portfolio.json` with DefiLlama protocol ids to get EMERGENCY alerts when a protocol you use appears in Recent Hacks. See `assets/portfolio.json.example`.
- **"Why not just listen to the chain?"** If the user (or a skeptic) asks why use DefiLlama instead of indexing the blockchain directly: (1) **Complexity**—listening to one protocol (e.g. Aave) means custom indexing per chain (Ethereum, Arbitrum, Base, etc.); DefiLlama gives one API for all. (2) **Data quality**—raw chain data is noisy (flash loans, double-counting); DefiLlama adapters are battle-tested. (3) **Cost**—real-time chain listening usually needs paid RPC ($50–500/mo); this skill is free. Trade-off: a few minutes of latency for zero infra and one config. See README "Why DefiLlama instead of just listening to the chain?" for the full comparison table.
- **Latency**: The agent does not read the chain directly; it reads the DefiLlama API. Alerts arrive only after DefiLlama has updated (TVL ~5–15 min, hacks often faster) and the next OpenClaw heartbeat runs. To get alerts sooner: (1) run the skill more often—e.g. `python3 scripts/run_schedule.py --minutes 10` from the skill root (runs all four scripts every 10 min until Ctrl+C), or (2) set OpenClaw's heartbeat to 5–10 min. If the user asks "when will I get notified?" or "how do I run the skill more often?", explain the data relay and suggest `run_schedule.py --minutes 10` or tightening the heartbeat.
