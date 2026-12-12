#!/usr/bin/env python3
"""Generate .claude-plugin/marketplace.json from skills/tradermonty/*.

Run from anywhere:  python3 scripts/build_marketplace.py
Edit EXCLUDE / OPTIONS below, re-run, commit the result.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "skills" / "tradermonty"

# Not exposed: conflicts with FinX rules (see skills/tradermonty/UPSTREAM.md) or risky behavior.
EXCLUDE = {
    # shorting / non-equity (out of approved universe)
    "parabolic-short-trade-planner", "pair-trade-screener", "futures-position-sizer",
    "crypto-regime-analyzer", "fxmacrodata-calendar", "mt5-robot-tester",
    # name overlap with FinX deterministic gates; upstream versions are advisory only
    "position-sizer", "pre-trade-discipline-gate", "drawdown-circuit-breaker",
    # broker credentials / order-adjacent
    "portfolio-manager", "vcp-intraday-entry",
    # dynamic code execution, spawns CLIs, opens browser
    "trader-memory-core", "edge-hint-extractor", "skill-idea-miner",
    "dual-axis-skill-reviewer", "finviz-screener",
    # skill-authoring meta tools, not trading
    "skill-designer", "skill-integration-tester",
}
# Opt-in plugin: theoretical options analysis (Black-Scholes, P/L sim). No orders.
OPTIONS = {"options-strategy-advisor"}

def paths(names):
    return [f"./skills/tradermonty/{n}" for n in sorted(names)]

# alpacahq/alpaca-skills (Apache-2.0), vendored unmodified under skills/alpaca/.
# broker-api/* is NOT exposed: Broker API = account onboarding, funding, journals (money movement).
ALPACA_RESEARCH = ["./skills/alpaca/trading-api/backtest"]
# These submit PAPER orders. Opt-in plugin; FinX rules still apply (sizer + gate + breaker + per-order approval).
ALPACA_PAPER = [f"./skills/alpaca/trading-api/{n}" for n in ("paper-trading", "paper-trading-cli", "paper-trading-mcp")]

all_skills = {p.name for p in SRC.iterdir() if (p / "SKILL.md").exists()}
core = all_skills - EXCLUDE - OPTIONS
m = {
    "name": "finx",
    "owner": {"name": "ankurkumarz"},
    "metadata": {"description": "FinX trading-research skills (paper trading only, educational, not investment advice)."},
    "plugins": [
        {"name": "finx-research", "source": "./", "strict": False,
         "description": f"{len(core)} vetted tradermonty research/screening/analysis skills. No order placement.",
         "skills": paths(core) + ALPACA_RESEARCH},
        {"name": "finx-options", "source": "./", "strict": False,
         "description": "Options strategy analysis (theoretical pricing/Greeks/P&L). Analysis only, no orders.",
         "skills": paths(OPTIONS)},
        {"name": "finx-alpaca-paper", "source": "./", "strict": False,
         "description": "Alpaca paper-trading skills. THEY CAN SUBMIT PAPER ORDERS: opt-in only; every order needs your explicit approval. Paper endpoint only.",
         "skills": ALPACA_PAPER},
    ],
}
out = ROOT / ".claude-plugin" / "marketplace.json"
out.write_text(json.dumps(m, indent=2) + "\n")
print(f"alpaca_research={len(ALPACA_RESEARCH)} alpaca_paper={len(ALPACA_PAPER)} core={len(core)} options={len(OPTIONS)} excluded={len(EXCLUDE)} total={len(all_skills)}")

# Project-scoped links: <repo>/.claude/skills/<name> -> ../../skills/... (relative, committed).
# Launching Claude Code from this repo loads these; nothing is written to ~/.claude.
# Paper-order skills are NOT linked here; use scripts/sync-skills.sh --with-paper deliberately.
import os
link_dir = ROOT / ".claude" / "skills"
link_dir.mkdir(parents=True, exist_ok=True)
for old in link_dir.iterdir():
    if old.is_symlink():
        old.unlink()
for pl in m["plugins"]:
    if pl["name"] == "finx-alpaca-paper":
        continue
    for p in pl["skills"]:
        name = Path(p).name
        name = "alpaca-" + name if "/alpaca/" in p else name
        name = "finx-" + name  # slash-menu name = link name; type /finx to list all
        os.symlink(os.path.join("..", "..", p[2:]), link_dir / name)
print("linked", len(list(link_dir.iterdir())))
