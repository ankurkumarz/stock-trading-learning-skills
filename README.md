# stock-trading-learning-skills

Vendored third-party trading skills (tradermonty, alpacahq) packaged for Claude Code. **Paper trading only. Educational tooling, not investment advice.**

## Project-scoped by design (no global install)
Launch Claude Code **from this repo** and everything loads at project scope; nothing is written to `~/.claude`:
```bash
git clone https://github.com/ankurkumarz/stock-trading-learning-skills && cd stock-trading-learning-skills
export ALPACA_API_KEY=... ALPACA_SECRET_KEY=...   # paper keys, optional, only for the MCP data server
claude
```
- Skills: committed symlinks in `.claude/skills/`, all named `finx-<skill>` so typing `/finx` lists them (61 vetted skills; regenerate with `python3 scripts/build_marketplace.py`).
- MCP: `.mcp.json` (Alpaca data tools, paper, pinned). Claude Code asks you to approve project MCP servers on first launch.
- Settings: `.claude/settings.json` denies Alpaca order tools by name.
- The paper-order Alpaca skills are not linked by default.

## Official Alpaca `alpaca-trading` plugin (paper only, project-scoped)
Upstream: `alpacahq/agentic` (marketplace `alpaca-plugins`). The plugin is only a manifest that registers **two** OAuth MCP servers: live (`api.alpaca.markets/mcp`) and paper (`paper-api.alpaca.markets/mcp`). It has no skills and no way to omit the live server, so we do **not** install the plugin. `.mcp.json` instead carries only the paper endpoint (Alpaca's documented manual config), and `.claude/settings.json` denies the live server, the plugin-namespaced servers, and order/write-style tools by name (tool names are unverified, since they sit behind OAuth: check `/mcp`).

Local steps (nothing global):
```bash
cd stock-trading-learning-skills
export ALPACA_API_KEY=... ALPACA_SECRET_KEY=...   # PAPER keys only
scripts/check-alpaca-paper.sh                     # read-only: GET /v2/account + /v2/clock on the paper host
claude                                            # approve project MCP servers, then /mcp -> alpaca-trading-paper -> Authenticate
```
In `/mcp`, authenticate with your **paper** account only, and confirm no live server is listed.

## Use from your options repo (still project-scoped)
Symlinks into that repo's own `.claude/skills` (not global):
```bash
~/path/to/stock-trading-learning-skills/scripts/sync-skills.sh ~/sandbox/github/options-trading-agent
```
(`--with-paper` adds the paper-order skills.) Links are named `finx-<skill>` (the link name is the slash-menu name; upstream files are untouched). Your repo's `options-wheel` skill is untouched. Add `.claude/skills/` symlinks to that repo's `.gitignore` if you don't want them committed. For MCP there, copy `.mcp.json` into it.

## Plugin marketplace (optional)
Only if you want plugin install: use project scope explicitly, since the default is user (global) scope:
```
/plugin marketplace add ankurkumarz/stock-trading-learning-skills --scope project
/plugin install finx-research@finx --scope project
```
(Unverified in a live local session; if flags differ, use `/plugin` menu and pick "project".)

Plugins:
| Plugin | What | Orders? |
| --- | --- | --- |
| `finx-research` | 59 vetted tradermonty skills + Alpaca backtest | No |
| `finx-options` | options-strategy-advisor (theoretical pricing/Greeks/P&L) | No |
| `finx-alpaca-paper` | Alpaca paper-trading skills | **Yes, paper only. Opt-in, not installed above.** |

Excluded on purpose (shorting, futures/crypto/FX, broker keys, dynamic code exec, same-name overlap with FinX gates, Alpaca Broker API): see `scripts/build_marketplace.py` and `skills/*/UPSTREAM.md`.

### No-plugin alternative
```bash
git clone https://github.com/ankurkumarz/stock-trading-learning-skills ~/skills-repo
~/skills-repo/scripts/sync-skills.sh ~/sandbox/github/options-trading-agent   # symlinks into .claude/skills
```
(Add `--with-paper` to include the paper-order skills.) Your repo's own `options-wheel` skill is untouched.

## MCP
`.mcp.json` is pinned to `alpaca-mcp-server==2.4.1` with `stock-data,options-data` toolsets and paper mode; after `/mcp`, check the tool list has no order tools (toolset names are from upstream docs, unverified). Your options repo's notes say the Alpaca MCP returned 401 with your creds there; its Python `.env` path is the working one. Keys come from env only, never committed.

## Rules
Paper only. Any order needs a position-sizer pass, gate GO, fresh circuit-breaker, and your approval of the exact order. Never commit keys. Updating vendored code = re-copy from upstream and bump the commit in UPSTREAM.md.

## CI
`.github/workflows/ci.yml` runs on every PR and push to `main` (read-only token, no secrets, no deploy):
- **validate**: `scripts/ci/check_repo.py` checks SKILL.md frontmatter/names, symlinks, marketplace + `.claude/skills` in sync with `build_marketplace.py`; `.mcp.json` pinned, paper-only, data toolsets only; order tools stay denied in `.claude/settings.json`; excluded skills never linked; workflows pinned by SHA; static scan of exposed skills' code (eval/exec, shell exec, pipe-to-shell, runtime installs, `~/.claude` writes, order placement, unexpected hosts) against `.github/security/scan-baseline.json`.
- **lint**: ruff (errors only) + shellcheck on `scripts/`, actionlint on workflows.
- **secrets**: gitleaks (pinned, checksum-verified) over history and tree; reviewed false positives in `.gitleaks.toml`.
- **skill-scan** (`skill-scan.yml`): NVIDIA SkillSpector via `NPJigaK/skillspector-action` (SHA-pinned, static mode, changed skills only, fails on critical, SARIF to the Security tab). Complements the custom scan above.
Run locally: `python3 -I scripts/ci/check_repo.py all`. After deliberately reviewing a new vendored skill/update, refresh the baseline: `python3 -I scripts/ci/check_repo.py scan --update-baseline` and commit it (the diff is the review).

## Windows

Git on Windows usually checks symlinks out as plain text files, so `.claude/skills/finx-*` looks empty to Claude Code. No Developer Mode needed; from the repo root in PowerShell:

```powershell
git pull
powershell -ExecutionPolicy Bypass -File scripts\sync-skills.ps1
```

This swaps the links for directory junctions (project-local, nothing global). Re-run it after each `git pull`, then restart `claude` from the repo root and type `/finx`. Add `-WithPaper` only to also link the paper-order skills. `git pull` may complain about those paths; run `git update-index --no-skip-worktree -- .claude/skills` first, pull, then re-run the script.

## API keys (which skills need what)

Found by searching each skill's files for key names, not by running them. A mention may mean optional, so check the skill's own SKILL.md. Never put keys in files, chat or commits; use environment variables only.

| Needs | Skills (without the `finx-` prefix) |
|---|---|
| No key mentioned | market-breadth-analyzer, uptrend-analyzer, sector-analyst, breadth-chart-analyst, us-market-bubble-detector, backtest-expert, exit-manager, volatility-target-sizer, scenario-analyzer, market-environment-analysis, market-news-analyst, us-stock-analysis, technical-analyst*, trade-hypothesis-ideator, trade-performance-coach, stanley-druckenmiller-investment, edge-* (except edge-candidate-agent inputs), residual-edge-analyzer, weekly-performance-digest, dividend-growth-ranker, data-quality-checker |
| `FMP_API_KEY` (Financial Modeling Prep, free tier is rate-limited) | vcp-screener, canslim-screener, ftd-detector, market-top-detector, macro-regime-detector, earnings-calendar, earnings-trade-analyzer, economic-calendar-fetcher, pead-screener, exposure-coach, institutional-flow-tracker, options-strategy-advisor, signal-postmortem, strategy-pivot-designer, cot-contrarian-detector, news-reaction-failure-analyzer, ibd-distribution-day-monitor, kanchi-dividend-sop, downtrend-duration-analyzer, us-undervalued-growth-screener, stockbee-* (all five) |
| `FINVIZ_API_KEY` (Finviz Elite, paid) | theme-detector, value-dividend-screener, dividend-growth-pullback-screener (also FMP) |
| `ALPACA_API_KEY` + `ALPACA_SECRET_KEY` (paper keys only) | alpaca-backtest, trading-skills-navigator (optional) |

\* technical-analyst mentions FMP; it can work from chart images.

Set a key for the current session only:

```powershell
$env:FMP_API_KEY = "your-key"   # Windows PowerShell; then start claude from the same window
```
```bash
export FMP_API_KEY="your-key"   # macOS/Linux
```

For a permanent Windows setting use `setx FMP_API_KEY "your-key"` and open a new terminal. Start with the no-key skills; add FMP for the VCP/FTD/market-top set.
