# stock-trading-learning-skills

Vendored third-party trading skills (tradermonty, alpacahq) packaged for Claude Code. **Paper trading only. Educational tooling, not investment advice.**

## Use from your options repo (local Claude Code)

One-time, from your options repo folder:

```bash
cd ~/sandbox/github/options-trading-agent
claude
```
then inside Claude Code:
```
/plugin marketplace add ankurkumarz/stock-trading-learning-skills
/plugin install finx-research@finx
/plugin install finx-options@finx
```
Restart / `/reload-plugins`, then `/skills` should list them. Update later with `/plugin marketplace update finx`.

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

## MCP (optional, market data only)
Not auto-enabled; plugins here ship no MCP servers. To add Alpaca data tools to your options repo:
```bash
export ALPACA_API_KEY=...        # paper keys, in your shell/secret store, never committed
export ALPACA_SECRET_KEY=...
cp mcp/alpaca-readonly.mcp.json ~/sandbox/github/options-trading-agent/.mcp.json
```
Then merge `mcp/settings.deny-orders.json` into that repo's `.claude/settings.json` (blocks order tools by name). The server version is pinned (`2.4.1`) and limited to `stock-data,options-data` toolsets; after `/mcp`, check the actual tool list and confirm no order tools appear (toolset names are from upstream docs, not verified here). Note: your options repo's notes say the Alpaca MCP returned 401 with your creds there; its Python `.env` path is the working one.

## Rules
Paper only. Any order needs a position-sizer pass, gate GO, fresh circuit-breaker, and your approval of the exact order. Never commit keys. Updating vendored code = re-copy from upstream and bump the commit in UPSTREAM.md.
