# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- (Add new changes here before a release.)

## [1.0.0] - Initial release

- TVL watchdog: ALERT when protocol TVL drops beyond threshold; HEARTBEAT_OK otherwise.
- Capital flow: ROTATION and SENTIMENT via stablecoins.llama.fi.
- Bridge surge: BRIDGE_SURGE when chain volume exceeds 7-day average multiplier.
- Metrics guard: EMERGENCY when a portfolio protocol appears in DefiLlama Recent Hacks.
- True growth: BULLISH_DIVERGENCE (TVL down, USD inflows up); optional Pro key.
- Unlocks monitor: DUMP_RISK for portfolio protocols with large upcoming unlocks; optional Pro key.
- Revenue guard: VALUE when fees/revenue growth exceeds threshold.
- full_briefing.py: one-shot Security Audit running the full Execution Policy chain.
- SKILL.md: Execution Policy (cheat sheet) for agent hand-off and synthesis.
- OpenClaw prep: openclaw/README.md (Quick Start), HEARTBEAT.md.example, allowed-tools in SKILL.md.
- Standalone: run_schedule.py, config.json, assets/ state; no OpenClaw required.

[Unreleased]: https://github.com/Neros0/defillama-watchdog/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/Neros0/defillama-watchdog/releases/tag/v1.0.0
