# DeFiLlama Protocol Watchdog (DeFi Guardian)

[![Code Quality & Tests](https://github.com/Neros0/defillama-watchdog/actions/workflows/test.yml/badge.svg)](https://github.com/Neros0/defillama-watchdog/actions)
[![License: MIT](https://img.shields.io/github/license/Neros0/defillama-watchdog?color=blue&style=flat-square)](LICENSE)
[![Python 3.7+](https://img.shields.io/badge/python-3.7+-blue.svg?logo=python&logoColor=white&style=flat-square)](https://www.python.org/downloads/)
[![OpenClaw / skills.sh](https://img.shields.io/badge/OpenClaw-2026_Compatible-orange?logo=openai&style=flat-square)](https://skills.sh)
[![Data: DeFiLlama](https://img.shields.io/badge/Data-DeFiLlama-brightgreen?logo=llama&style=flat-square)](https://defillama.com)
[![GitHub stars](https://img.shields.io/github/stars/Neros0/defillama-watchdog?style=social)](https://github.com/Neros0/defillama-watchdog/stargazers)

Proactively monitor DeFi protocols and get alerted when TVL drops beyond your threshold. No dashboards to refresh—your agent (OpenClaw, Claude Code, Cursor, etc.) runs the check on a schedule and pushes alerts to you over Telegram, WhatsApp, or your preferred channel.

**Use case:** "Alert me if any of my watched protocols lose more than 10% TVL in one check." The watchdog runs in the background and only speaks when your money might be at risk.

**Out of the box:** The repo ships with a default `config.json` (watch list: Aave V3, Uniswap V3, Lido; 10% threshold). Install with OpenClaw below; optionally add `assets/portfolio.json` for hacks/unlocks matching and `.env` with `DEFILLAMA_PRO_API_KEY` for Pro features (inflows, unlocks).

### Install with OpenClaw (recommended)

```bash
npx skills add Neros0/defillama-watchdog
```

Then configure your watch list and Telegram—see [Preparing for OpenClaw](#preparing-for-openclaw-before-you-install) and [openclaw/README.md](openclaw/README.md). We recommend using this skill with OpenClaw so you get scheduled checks, risk chaining, and alerts to Telegram/WhatsApp without extra setup.

### How this fits with [DefiLlama's tools](https://defillama.com/tools)

DefiLlama's tools (Sheets, LlamaSwap, Borrow Aggregators, Yields, etc.) are **pull**: you open the site and look. This skill is **push**: an agent runs on your machine, watches the same data on a schedule, and alerts you (e.g. Telegram/WhatsApp) only when something crosses your threshold. It doesn't replace their tools—it's the **notification and automation layer** that uses DefiLlama as the data source. The more tools they add, the more valuable an agent that monitors and summarizes them becomes.

**[LlamaAI](https://defillama.com/ai)** (DefiLlama's paid conversational AI) is great for research: "Show me top protocols with growing TVL," deep reports, charts. It's **pull** and **reactive**. This skill is **free**, **local**, and **proactive**: it doesn't wait for you to ask—it runs on a heartbeat and notifies you when your watched protocols cross your risk threshold. LlamaAI helps you find alpha; this skill helps you **guard what you already have**.

### Why DefiLlama instead of "just listening to the chain?"

People sometimes ask: why not index the blockchain directly for real-time TVL? The trade-off is **operational simplicity and cost** vs **raw latency**.

- **Complexity (multichain).** To "listen" to Aave you need custom indexing per chain: Ethereum, Arbitrum, Base, Polygon, Avalanche, etc.—different block times, RPC quirks, event ABIs. DefiLlama is a **standardized layer**: one API, one JSON shape, all chains. You trade a few minutes of delay for orders of magnitude less engineering.
- **Data quality.** Raw chain data is noisy: flash loans look like deposits; LP tokens and underlying assets can double-count. DefiLlama's adapters are battle-tested and open-source; they define what actually counts as TVL. You inherit that logic instead of reimplementing it.
- **Cost.** Reliable, low-latency chain listening usually means paid RPC (Alchemy, QuickNode, etc.), often $50–500/month. This skill **costs nothing**: it hits a public API every few minutes and runs on a laptop or a $5 VPS.

|             | Direct on-chain indexing | This watchdog (DefiLlama API)     |
| ----------- | ------------------------ | --------------------------------- |
| Setup       | Days/weeks per protocol  | Minutes (add a slug to config)    |
| Cost        | Paid RPC typical         | Free                              |
| Scalability | More chains = more infra | Add slugs, same infra             |
| Latency     | Near real-time           | ~5–15 min after DefiLlama updates |

This project is not a high-frequency bot; it's a **proactive insurance policy**. If TVL drops 20% over 10 minutes, you still have time to react. The goal is to turn "check dashboards and hacks manually" into "get one notification when it matters."

## What’s in this repo

| Path                            | Purpose                                                                                                                                                                             |
| ------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `SKILL.md`                      | Skill definition for agents: when to use, how to run, how to interpret output                                                                                                       |
| `config.json`                   | Watch list, threshold, `chains`, `capital_flow`, `bridge`, `metrics_guard`, `true_growth`, `unlocks_monitor`, `revenue_guard`, `pro`                                                |
| `.env.example`                  | Template for env vars (copy to `.env` and add `DEFILLAMA_PRO_API_KEY`); `.env` is gitignored                                                                                        |
| `requirements.txt`              | Dependencies (stdlib-only by default; optional pandas/requests noted)                                                                                                               |
| `scripts/setup.sh`              | Environment setup: creates `assets/`, checks Python, optional venv                                                                                                                  |
| `scripts/init_skill.py`         | First-run: ensures `assets/`, prompts for portfolio or scans for `portfolio.json`, dry-run DefiLlama API                                                                            |
| `scripts/watchdog.py`           | TVL watchdog: compares protocol TVL to last run, prints ALERT or HEARTBEAT_OK; supports `--json`                                                                                    |
| `scripts/capital_flow.py`       | Capital flow: rotation radar + stablecoin sentiment; supports `--json`                                                                                                              |
| `scripts/bridge_monitor.py`     | Bridge surge: 24h volume vs 7-day average per chain; BRIDGE_SURGE when spike; supports `--json`                                                                                     |
| `scripts/metrics_guard.py`      | Yield & Risk: portfolio vs DefiLlama Recent Hacks; EMERGENCY if match; supports `--json`                                                                                            |
| `scripts/true_growth.py`        | Smart Money: BULLISH_DIVERGENCE when TVL down but USD inflows positive; may need Pro key; supports `--json`                                                                         |
| `scripts/unlocks_monitor.py`    | Dump Watch: DUMP_RISK when portfolio protocol has unlock >1% supply in 72h; may need Pro key; supports `--json`                                                                     |
| `scripts/revenue_guard.py`      | Sustainability: VALUE when fees/revenue up >10%; uses free /summary/fees; supports `--json`                                                                                         |
| `scripts/run_schedule.py`       | Run all checks every N minutes (default 10); for use when OpenClaw heartbeat is not available                                                                                       |
| `scripts/full_briefing.py`      | One-shot "Security Audit": runs full Execution Policy chain (tvl → rotation → hacks → bridge → inflows → unlocks → revenue) per config; use for "run all checks" or "full briefing" |
| `scripts/defillama_pro.py`      | Shared helper: reads Pro API key from env or config, used by true_growth, unlocks_monitor, bridge_monitor                                                                           |
| `scripts/pro_analyst.py`        | Pro skeleton: run with a key to test Pro endpoints (unlocks, inflows); without key prints notice; template for more Pro features                                                    |
| `assets/last_tvl.json`          | Previous TVL state (created by watchdog)                                                                                                                                            |
| `assets/last_capital_flow.json` | Previous capital flow state (created by capital_flow.py)                                                                                                                            |
| `assets/last_bridge_data.json`  | 7-day bridge volume history (created by bridge_monitor.py)                                                                                                                          |
| `assets/portfolio.json`         | Your protocol list by DefiLlama id (optional; copy from `portfolio.json.example`) for hacks matching                                                                                |

## Quick start (with OpenClaw)

The intended way to use this skill is with **OpenClaw** (or another agent that supports skills): install via `npx skills add Neros0/defillama-watchdog`, then set your watch list and Telegram in [Preparing for OpenClaw](#preparing-for-openclaw-before-you-install). OpenClaw is the brain and delivery vehicle—it runs the checks on a heartbeat, chains the signals, and sends you alerts when thresholds are breached.

If you need to run scripts directly (e.g. to test or in an environment without OpenClaw), you're responsible for setting up schedules and alerting yourself:

1. **Clone and enter the repo** (or use the skill folder after `npx skills add`):
   ```bash
   git clone https://github.com/Neros0/defillama-watchdog.git
   cd defillama-watchdog
   ```
2. **Prepare environment:** Run `bash scripts/setup.sh` and `python3 scripts/init_skill.py` to create `assets/` and verify DefiLlama API.
3. **Edit `config.json`:** Set `watch_list` (DefiLlama slugs), `threshold` (e.g. `0.10` = 10%), and `chains` (omit = total TVL; `"all"` = per chain).
4. **Run the watchdog:** `python3 scripts/watchdog.py`. First run seeds `assets/last_tvl.json` and prints `HEARTBEAT_OK`; later runs print `ALERT: ...` when a protocol drops ≥ threshold. Add `--json` for structured output.

5. **Capital flow (rotation + sentiment)** — optional

   ```bash
   python3 scripts/capital_flow.py
   ```

   - Uses [stablecoins.llama.fi](https://stablecoins.llama.fi) to compare 24h stablecoin supply per chain (rotation) and total stablecoin supply change (sentiment). Prints `ROTATION:` or `SENTIMENT:` when thresholds are crossed, else `HEARTBEAT_OK`.
   - In `config.json`, `capital_flow.rotation_chains` lists chains to compare (e.g. Ethereum, Solana, Arbitrum, Base). `rotation_threshold_pct` (default 1) and `sentiment_threshold_pct` (default 0.5) control sensitivity.

6. **Bridge surge (hot chain)** — optional

   ```bash
   python3 scripts/bridge_monitor.py
   ```

   Compares 24h bridge volume per chain to 7-day average; prints `BRIDGE_SURGE: ...` when a chain exceeds `config.bridge.surge_multiplier`. Config: `bridge.enabled`, `bridge.chains`, `bridge.surge_multiplier`. The DefiLlama bridge endpoint may return 404 until available; script handles it gracefully. Supports `--json`.

7. **True growth (BULLISH_DIVERGENCE)** — optional  
   `python3 scripts/true_growth.py` — Alerts when a watched protocol has negative TVL change but positive USD inflows. Config: `true_growth.enabled`. Inflows API may require [DefiLlama Pro](https://defillama.com/subscription) key: set `DEFILLAMA_PRO_API_KEY` or `true_growth.pro_api_key`.

8. **Unlocks (DUMP_RISK)** — optional  
   `python3 scripts/unlocks_monitor.py` — Alerts when a protocol in `assets/portfolio.json` has an unlock >`supply_threshold_pct` (default 1%) in the next 72h. Config: `unlocks_monitor.enabled`, `next_hours`, `supply_threshold_pct`. Emissions API may require Pro key.

9. **Revenue guard (VALUE)** — optional  
   `python3 scripts/revenue_guard.py` — Alerts when a protocol's fees/revenue are up more than `revenue_change_threshold_pct` (default 10%). Config: `revenue_guard.enabled`, `revenue_change_threshold_pct`, optional `dataType` (dailyFees | dailyRevenue | dailyHoldersRevenue). Uses free fees API.

10. **Metrics guard (Hacks vs portfolio)** — optional

- Copy `assets/portfolio.json.example` to `assets/portfolio.json` and add your protocols by **DefiLlama protocol id** (from [DefiLlama Protocols](https://defillama.com/protocols) or the API). Example: `[{"id": "1599", "name": "Aave V3"}, {"id": "182", "name": "Lido"}]`.
- Run `python3 scripts/metrics_guard.py`. If any protocol in your portfolio appears in DefiLlama Recent Hacks within the last 7 days (configurable via `metrics_guard.hacks_lookback_days`), it prints `EMERGENCY: ...`. Otherwise `HEARTBEAT_OK`.

**Security Audit (one-shot full briefing)**  
To run the entire Execution Policy chain once (tvl → rotation → hacks → bridge → inflows → unlocks → revenue, per `config.json`), use:

```bash
python3 scripts/full_briefing.py
```

Add `--json` for structured output from each script. The agent (or you) then synthesizes the output into one narrative per SKILL.md.

## Testing that alerts work (without waiting for real drops)

1. Run once to create `assets/last_tvl.json`:
   ```bash
   python3 scripts/watchdog.py
   ```
2. Open `assets/last_tvl.json` and **increase** one value (e.g. double `"aave-v3"`). Save.
3. Run again:
   ```bash
   python3 scripts/watchdog.py
   ```
   You should see something like: `ALERT: AAVE V3 TVL dropped by 50.0% (threshold 10%).`

## What an alert looks like (Telegram example)

When the agent detects a risk and synthesizes output (e.g. after an ALERT or EMERGENCY), you get a short narrative, not raw JSON. Example of what your bot might send:

```
🛡️ DEFI GUARDIAN ALERT
Protocol: Aave V3 (Ethereum)
Signal: ALERT (TVL Drop)
Change: -12.4% ($1.2B → $1.05B)

Chained checks:
🔄 Rotation: Stablecoins moving to Base (+4%)
⚠️ Hacks: No matching hacks in last 24h.

Verdict: Market rotation likely; monitor for further exits.
```

The exact format depends on your agent (OpenClaw, etc.); the skill provides the data and Execution Policy so the agent can produce this kind of summary.

## We recommend OpenClaw

This skill is designed to be used with **OpenClaw** (or another agent that supports skills). You *can* run the scripts without an agent—but then you're on your own for alerts, schedules, and wiring output to Telegram or elsewhere. With OpenClaw, all of that is handled for you, and more: the agent can think for itself and take actions on its own. **OpenClaw is the brain and delivery vehicle**; this skill is the DeFi logic it runs.

|               | With OpenClaw / agent (recommended)                                | Standalone (no agent)                                                                     |
| ------------- | ------------------------------------------------------------------ | ------------------------------------------------------------------------------------------ |
| **Execution** | Agent runs on a schedule for you                                   | You run `python3 scripts/watchdog.py` (or cron / run_schedule) and wire alerts yourself    |
| **Context**   | Conversational: "Why did TVL drop?" → agent cross-references flow, hacks, etc. | Raw output (ALERT / HEARTBEAT_OK) only                                                    |
| **Alerting**  | Agent pushes to Telegram, WhatsApp, Slack                         | You set up your own notifications                                                         |
| **Schedule**  | Natural-language or UI scheduling in the agent                     | You set up cron or run_schedule.py                                                        |

**Why OpenClaw?** (1) **Brain + delivery** — OpenClaw runs the checks, chains TVL + rotation + hacks into one narrative, and pushes alerts; no cron or custom wiring. (2) **It can think** — The agent can say "TVL is down 10% but capital is rotating to Solana; this looks like a sector move, not a hack," and act on that. (3) **Push, not pull** — The data finds you when it matters.

If you cannot use an agent, the scripts in `scripts/` are plain Python and can be run manually or via cron; you'll need to set up schedules and alerting yourself. We still recommend OpenClaw for the best experience.

## Preparing for OpenClaw (before you install)

Set these up **now** so when you install OpenClaw you only need to connect Telegram and add the heartbeat.

| What               | Where     | Action                                                                                                                                                     |
| ------------------ | --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **.env**           | Repo root | Copy `.env.example` to `.env`. Set `DEFILLAMA_PRO_API_KEY` if you use Pro (inflows/unlocks). Telegram bot token is configured in OpenClaw later, not here. |
| **config.json**    | Repo root | Set `watch_list`, `threshold`, `chains`; enable `capital_flow`, `bridge`, `metrics_guard`, `true_growth`, `unlocks_monitor`, `revenue_guard` as you like.  |
| **portfolio.json** | assets/   | Copy `assets/portfolio.json.example` to `assets/portfolio.json` and add your DefiLlama protocol ids (for hacks + unlocks).                                 |
| **Test**           | Repo root | Run `python3 scripts/full_briefing.py` once to confirm APIs and scripts work.                                                                              |

**After you install OpenClaw:** See **[openclaw/README.md](openclaw/README.md)** for: (1) one-time Telegram setup (BotFather → `openclaw config set` → pairing), (2) proactive heartbeat (copy `openclaw/HEARTBEAT.md.example` to `~/.openclaw/HEARTBEAT.md`), and (3) the "Security Audit" natural-language command. That turns full_briefing into a 24/7 DeFi Sentinel that only messages you when there’s a risk.

## Tools (for agents)

When this repo is used as a **skill** (e.g. with OpenClaw or via skills.sh), the agent treats each script as a **named tool**: `tvl_check`, `rotation_check`, `bridge_check`, `hacks_check`, `inflows_check`, `unlocks_check`, `revenue_check`, and `full_briefing`. The skill defines exactly how to **chain** these tools when risk is detected (e.g. TVL ALERT → run rotation check and hacks check, then synthesize one narrative and optionally add bridge/unlocks/inflows/revenue context). For the full **Tools** table and **Hand-off and risk chaining** steps, see **[SKILL.md — Tools and Hand-off](SKILL.md#tools-scripts-as-agent-tools)**.

## Using with OpenClaw / skills.sh

- **OpenClaw:** Install the skill (e.g. from this repo or a local folder). The agent runs `python3 scripts/watchdog.py` on its heartbeat and, on ALERT, follows the hand-off sequence in SKILL.md (rotation + hacks + optional bridge/unlocks/inflows/revenue), synthesizes a short narrative, and can send to your Telegram/WhatsApp.
- **skills.sh:** Publish this repo (with `SKILL.md` at the root) and add it to the registry:
  ```bash
  npx skills add Neros0/defillama-watchdog
  ```
  See [skills.sh](https://skills.sh/) and the [SKILL.md format](https://www.skillsdirectory.com/docs/skill-md-format) for details.

## Networks

The watchdog uses DefiLlama’s data for **all networks** it tracks (Ethereum, Arbitrum, Base, Solana, etc.). By default it watches **total TVL** (sum across all chains). To get alerts per network, set `"chains": "all"` or `"chains": ["Ethereum", "Arbitrum", ...]` in `config.json`.

## Protocol slugs

Use DefiLlama **slugs** in `watch_list`, e.g. `aave-v3`, `lido`, `uniswap-v3`, `makerdao`. You can find slugs on [DefiLlama Protocols](https://defillama.com/protocols).

## When will I get an alert? (Latency)

The agent does **not** read the blockchain directly. It reads the **DefiLlama API**. So you get a notification only after:

1. **On-chain event** (e.g. hack, big withdrawal) happens.
2. **DefiLlama updates** its data (scrapes/adapters; typically ~5–15 minutes for TVL; the Recent Hacks list often updates within minutes).
3. **Your OpenClaw heartbeat** runs (e.g. every 10 or 30 minutes—you configure this).

So you will **not** get a message “then and there” the second something happens on-chain. You get it after DefiLlama has reflected it **and** the next scheduled run of the skill executes. To reduce delay: run the watchdog more often (e.g. every 5–10 minutes for hacks/TVL; capital flow and bridge surge can stay less frequent).

| Event type       | DefiLlama typically updates | Sensible heartbeat |
| ---------------- | --------------------------- | ------------------ |
| Major TVL drop   | ~5–15 min                   | Every 10 min       |
| Protocol hack    | Often 1–5 min               | Every 5 min        |
| Capital rotation | Hourly / daily              | 1–2× per day       |
| Bridge surge     | Hourly                      | Every 1 hour       |

## Running the skill more often

To get alerts sooner, run the checks more frequently. You can do any of the following.

**1. OpenClaw heartbeat (recommended)**  
Set OpenClaw's heartbeat (or schedule for this skill) to **5 or 10 minutes** so the agent runs the skill that often. Where you set this depends on your OpenClaw setup (e.g. agent config or UI).

**2. Scheduler script (without OpenClaw)**  
If you are not using OpenClaw, from the repo root run the full suite every N minutes: `python3 scripts/run_schedule.py --minutes 10`. Add `--json` for structured output. You will need to wire output to your own notification (e.g. Telegram) if you want alerts.

**3. Cron**  
To run only the TVL + hacks check every 10 minutes:

```bash
*/10 * * * * cd /path/to/defillama-watchdog && python3 scripts/watchdog.py && python3 scripts/metrics_guard.py
```

Adjust the path and add your notification (e.g. pipe to a script that sends Telegram) as needed.

## Bridge API note

**Bridge surge** is implemented in `scripts/bridge_monitor.py` (24h volume vs 7-day average). The DefiLlama endpoint may return 404 until the API is enabled; the script handles that gracefully.

## Publishing to skills.sh

This repo is a **single skill** (one `SKILL.md` at root) that uses **scripts** to fetch live data—a "tool-augmented" skill, unlike prompt-only skills that are just markdown. Keep the current layout: root `SKILL.md`, `scripts/`, `config.json`, `assets/`. After pushing to GitHub:

```bash
npx skills add Neros0/defillama-watchdog
```

Users get the full DeFi Guardian suite (TVL, capital flow, bridge surge, hacks). No need to split into `skills/tvl-watchdog/`, etc.: those repos use one markdown file per skill with no shared scripts; here one config and one assets folder serve all scripts.

## Requirements

- Python 3.7+
- Network access to `https://api.llama.fi` (no API key needed for TVL, fees, hacks, capital flow, bridge when available)

### Do I need an API key?

**No** for most features. The free DefiLlama API (no key) is enough for:

- TVL watchdog, capital flow (rotation/sentiment), hacks vs portfolio, revenue/fees guard, and bridge (when the free endpoint responds).

**Yes (Pro only)** if you want:

- **USD Inflows** (true_growth / BULLISH_DIVERGENCE), **Token Unlocks** (unlocks_monitor / DUMP_RISK), or bridge data when the free bridge endpoint returns 404.

**How to get a Pro key:** Go to [DefiLlama Subscription](https://defillama.com/subscription), choose the API/Pro tier, then find your API key in your account dashboard (API or Settings). Put it in `.env` as `DEFILLAMA_PRO_API_KEY=your_key_here` (see `.env.example`). No key → you can leave `.env` empty and ignore `pro_analyst.py`; all other scripts work as usual.

**Optional — DefiLlama Pro API key (setup):** For **inflows** (true_growth) and **unlocks/emissions** (unlocks_monitor), the API may require a [Pro subscription](https://defillama.com/subscription). The repo is set up so that **if you have a Pro key, you can use these features without code changes**:

- **Single place for the key:** Set `DEFILLAMA_PRO_API_KEY` or `DEFILLAMA_API_KEY` in your environment (preferred). **Copy `.env.example` to `.env`** and add your key there so scripts can load it; `.env` is gitignored. Alternatively set `pro.api_key` in `config.json` (with `pro.use_env_key` set to `false`). All Pro-capable scripts (true_growth, unlocks_monitor, bridge_monitor) use the shared helper in `scripts/defillama_pro.py`.
- **Config:** `config.json` has a `pro` section: `enabled`, `use_env_key`, and `features` (inflows, unlocks, yield_pools). You can disable Pro or individual features there.
- **Skeleton script:** Run `python3 scripts/pro_analyst.py` to verify your key and run example Pro checks (unlocks + inflows). Use it as a template to add more Pro-only logic. Without a key, it prints a short notice and exits.
- Per-script override: you can still set `pro_api_key` under `true_growth`, `unlocks_monitor`, or `bridge` if you want a different key for that script only.

## License

MIT
