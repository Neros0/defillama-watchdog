# OpenClaw Quick Start — DeFi Sentinel in Your Pocket

Get defillama-watchdog running with OpenClaw and Telegram so you get **proactive risk alerts** on your phone. No dashboards to refresh—the agent runs the checks and only messages you when something matters.

---

## Prerequisites

- **OpenClaw** installed on your PC.
- **defillama-watchdog** ready: `.env` set (optional Pro key), `config.json` and `assets/portfolio.json` configured, and `python3 scripts/full_briefing.py` runs successfully from the repo root.  
  → See the main [README — Preparing for OpenClaw](../README.md#preparing-for-openclaw-before-you-install).

---

## Step 1 — Connect Telegram (one-time)

1. **Create a bot**  
   In Telegram, open **@BotFather** → send `/newbot` → follow the prompts. Copy the **API Token**.

2. **Configure OpenClaw** (terminal):
   ```bash
   openclaw config set channels.telegram.botToken "YOUR_BOT_TOKEN"
   openclaw config set channels.telegram.enabled true
   openclaw gateway restart
   ```

3. **Pair your phone**  
   Open your new bot in Telegram → send `/start` → follow the pairing steps from the agent.

---

## Step 2 — Enable the heartbeat

So the agent runs a full briefing on a schedule and **only messages you when there’s a risk** (ALERT, EMERGENCY, etc.). No spam when everything is HEARTBEAT_OK.

1. **Copy the template** (from the defillama-watchdog repo root):
   ```bash
   cp openclaw/HEARTBEAT.md.example ~/.openclaw/HEARTBEAT.md
   ```

2. **Edit `~/.openclaw/HEARTBEAT.md`** (optional):
   - **Interval** — e.g. change "every 30 minutes" to 10 or 15 for faster checks.
   - **Morning briefing** — change "8 AM" to your time, or remove that line to skip a daily "all clear."
   - **Path** — if the skill lives under OpenClaw’s skills dir (e.g. `~/.openclaw/skills/defillama-watchdog`), make sure the first bullet runs `python3 scripts/full_briefing.py` from that directory.

3. **Restart OpenClaw** (or reload config) so it uses the new heartbeat.

---

## Step 3 — Use it

**Proactive alerts**  
The heartbeat runs `full_briefing.py` on schedule. When it sees ALERT, EMERGENCY, ROTATION, DUMP_RISK, etc., the agent synthesizes a short summary and sends it to your Telegram. When everything is HEARTBEAT_OK, it stays silent (unless you asked for a morning briefing).

**On-demand Security Audit**  
Text your bot:

- *"Run a full security audit on my DeFi portfolio."*
- *"Give me a full briefing."*
- *"Run all checks."*

The agent runs `python3 scripts/full_briefing.py`, applies the Execution Policy from SKILL.md, and sends a human-readable summary to your Telegram.

---

## Quick reference

| Goal | Action |
|------|--------|
| Faster checks | Edit `~/.openclaw/HEARTBEAT.md` → reduce "every 30 minutes" to 10 or 15. |
| Daily "all clear" | Keep the "8 AM morning briefing" line (or set your preferred time). |
| No daily message | Remove the morning-briefing line from HEARTBEAT.md. |
| Manual run | Say "full security audit" or "full briefing" to your bot. |

You’re set. Your agent is now a 24/7 DeFi Sentinel that only buzzes your phone when it matters.
