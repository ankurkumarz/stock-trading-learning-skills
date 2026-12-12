# Upstream source
Skills vendored unmodified from https://github.com/alpacahq/alpaca-skills (`skills/` directory) at commit 0e7c35163ae462730de1f4a0bfafceac82b7d59b. Apache License 2.0; see LICENSE.upstream. No NOTICE file upstream.

Third-party content. Treat as untrusted until reviewed. Educational tooling, not investment advice.

## FinX handling
- `trading-api/backtest`: exposed in `finx-research` (no orders).
- `trading-api/paper-trading`, `paper-trading-cli`, `paper-trading-mcp`: **can submit paper orders.** Exposed only via the opt-in `finx-alpaca-paper` plugin. They require the paper endpoint (`paper-api.alpaca.markets`) and stop on live, but they do NOT replace FinX rules: position-sizer pass, pre-trade gate GO, fresh circuit-breaker, and your explicit approval of each exact order are still required, and `config/risk-policy.yaml` is never edited.
- `broker-api/*`: NOT exposed (Broker API: onboarding, funding transfers, journals = money movement; not for a retail paper account).
- Keys: env only (`ALPACA_API_KEY`, `ALPACA_SECRET_KEY`); never `ALPACA_LIVE_TRADE=true`.
