# Local setup guide (for humans)

Educational tooling, not investment advice. **Paper trading only.** Agent rules live in [`AGENTS.md`](../AGENTS.md).

## Prerequisites
- [Claude Code](https://docs.claude.com/en/docs/claude-code) (`claude` on your PATH), git, Python 3.
- `uv` (provides `uvx`, used to launch the Alpaca data MCP server).
- Alpaca **paper** API keys: app.alpaca.markets > Paper Trading > API Keys.
- Optional, per skill: `FMP_API_KEY` (Financial Modeling Prep), `FINVIZ_API_KEY`. Many skills work without keys; see each `SKILL.md`.

## macOS / Linux
```bash
git clone https://github.com/ankurkumarz/stock-trading-learning-skills
cd stock-trading-learning-skills
export ALPACA_API_KEY=...        # PAPER key
export ALPACA_SECRET_KEY=...     # PAPER secret
scripts/check-alpaca-paper.sh    # optional, read-only: GET /v2/account and /v2/clock on the paper host
claude                           # always launch from the repo root
```
Skills are committed symlinks in `.claude/skills/`, all prefixed `finx-`. Type `/finx` to list them.

## Windows (PowerShell)
Git on Windows usually checks symlinks out as plain files, so the skills look empty. From the repo root:
```powershell
git pull
powershell -ExecutionPolicy Bypass -File scripts\sync-skills.ps1
```
This swaps the links for directory junctions (project-local, no Developer Mode). Re-run after every `git pull`, then restart `claude` from the repo root. Add `-WithPaper` only to also link the paper-order skills. If `git pull` complains about those paths: `git update-index --no-skip-worktree -- .claude/skills`, pull, re-run the script.
Set keys with `$env:ALPACA_API_KEY="..."; $env:ALPACA_SECRET_KEY="..."` before running `claude`.

## First session checklist
1. Claude Code asks you to trust the folder and approve project MCP servers in `.mcp.json`. Approve only after reading them.
2. Run `/mcp`. Confirm `alpaca-data` is connected and **no live server** (`api.alpaca.markets/mcp`) is listed.
3. Run `/mcp` > `alpaca-trading-paper` > Authenticate, using your **paper** account only.
4. Check the tool list shows no order tools (order tools are also denied in `.claude/settings.json`).
5. Type `/finx` and confirm skills appear. Restart `claude` if you just ran a sync script.

## MCP servers to configure
| Server | Where | Auth | Notes |
| --- | --- | --- | --- |
| `alpaca-data` | `.mcp.json`, stdio via `uvx alpaca-mcp-server==2.4.1` | `ALPACA_API_KEY`, `ALPACA_SECRET_KEY` env vars | Paper mode, toolsets `stock-data,options-data` only. |
| `alpaca-trading-paper` | `.mcp.json`, HTTP `https://paper-api.alpaca.markets/mcp` | OAuth in `/mcp`, paper account | Account/positions/orders reads. Write-style tools denied by name. |

Not configured on purpose: the live endpoint `https://api.alpaca.markets/mcp` and the official `alpaca-trading` plugin (it registers both live and paper servers and cannot omit live).
Known issue: in the options repo (`vedcraft/options-trading-agent`) the Alpaca MCP returned 401 with the keys used there; that repo's Python `.env` path works. If you see 401 here, re-check you are using paper keys, then fall back to `scripts/check-alpaca-paper.sh` to isolate keys from MCP.
Never commit keys. Use environment variables or a secret store only.

## Using these skills from the options repo
```bash
~/path/to/stock-trading-learning-skills/scripts/sync-skills.sh ~/path/to/options-trading-agent   # add --with-paper for paper-order skills
```
This symlinks `finx-*` skills into that repo's `.claude/skills`; copy `.mcp.json` over for MCP. Its own `options-wheel` skill is untouched.

## Optional: plugin install (project scope)
```
/plugin marketplace add ankurkumarz/stock-trading-learning-skills --scope project
/plugin install finx-research@finx --scope project
```
Unverified in a live session; the default scope is user (global), so keep `--scope project`.

## Troubleshooting
- `/finx` shows nothing: wrong directory, symlinks not materialized (Windows, see above), or `claude` not restarted.
- MCP not connecting: `uv` missing, env vars not exported in the same shell, or server not approved at the trust prompt.
- A skill needs `FMP_API_KEY`/`FINVIZ_API_KEY`: export it in the shell; never write it into files.
