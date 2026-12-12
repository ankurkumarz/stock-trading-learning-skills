# Upstream source
Skills vendored unmodified from https://github.com/tradermonty/claude-trading-skills
(`skills/` directory) at commit e7ef57c9f1a2e1fe252db2199de94f43701fcfee. MIT License, (c) 2026 TraderMonty; see LICENSE.upstream.

Third-party code. Treat all of it as untrusted until reviewed. Educational tooling, not investment advice.

## FinX project conflicts (do NOT use as-is)
- Options: `options-strategy-advisor` (no options in MVP).
- Shorting: `parabolic-short-trade-planner`, `pair-trade-screener` (no shorting in MVP).
- Non-equity: `futures-position-sizer`, `crypto-regime-analyzer`, `fxmacrodata-calendar`, `mt5-robot-tester` (out of approved universe).
- Same-name overlap with FinX gates: `position-sizer`, `pre-trade-discipline-gate`, `drawdown-circuit-breaker`. Upstream versions are advisory; they are NOT the FinX deterministic risk gateway or risk-policy.yaml.
- Broker: `portfolio-manager` (Alpaca setup docs mention live base URL; use paper only) and `vcp-intraday-entry` (reads Alpaca data, Alpaca keys). Never use live credentials.
- Dividend-income oriented (`kanchi-*`, `value-dividend-screener`, `dividend-growth-*`): income framing, not a quota.
- Dynamic execution: `trader-memory-core` (exec of its own fragment files), `edge-hint-extractor` (runs a user-supplied --llm-ideas-cmd), `skill-idea-miner`/`dual-axis-skill-reviewer` (spawn claude CLI), `finviz-screener` (opens browser).
- Env keys read: FMP_API_KEY, FINVIZ_API_KEY, ALPACA_*, FXMACRODATA_API_KEY. Provide via env only.

See also ../alpaca/UPSTREAM.md. Which skills are actually exposed is decided by scripts/build_marketplace.py (EXCLUDE list).
