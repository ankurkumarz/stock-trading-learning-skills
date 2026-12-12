#!/usr/bin/env python3
"""Repo policy checks for the FinX skills repo. Stdlib only, no network, fail-closed.

Usage: python3 -I scripts/ci/check_repo.py {structure|policy|actions|scan|all} [--update-baseline]

structure : SKILL.md frontmatter/name checks, symlink integrity, marketplace in sync
policy    : paper-only/pinned MCP config, order tools denied, excluded skills never linked
actions   : workflows pinned by SHA, read-only perms, no secrets/pull_request_target
scan      : static scan of EXPOSED skills' code for risky patterns + host allowlist,
            compared to a reviewed baseline (.github/security/scan-baseline.json)
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MARKET = ROOT / ".claude-plugin" / "marketplace.json"
BASELINE = ROOT / ".github" / "security" / "scan-baseline.json"
errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)
    print(f"::error::{msg}")


def load_marketplace() -> dict:
    return json.loads(MARKET.read_text())


def exposed_paths(m: dict, include_paper: bool = True) -> list[str]:
    return [p for pl in m["plugins"] for p in pl["skills"]
            if include_paper or pl["name"] != "finx-alpaca-paper"]


def build_excluded() -> set[str]:
    """Parse EXCLUDE from build_marketplace.py without executing it."""
    src = (ROOT / "scripts" / "build_marketplace.py").read_text()
    block = re.search(r"EXCLUDE\s*=\s*\{(.*?)\n\}", src, re.S)
    if not block:
        err("cannot parse EXCLUDE in scripts/build_marketplace.py")
        return set()
    return set(re.findall(r'"([a-z0-9-]+)"', re.sub(r"#.*", "", block.group(1))))


# ---------------------------------------------------------------- structure
def parse_frontmatter(text: str):
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    fm = {}
    for line in text[4:end].splitlines():
        mm = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if mm:
            fm[mm.group(1)] = mm.group(2).strip().strip("'\"")
    return fm


def check_structure() -> None:
    names = {}
    for sk in sorted(ROOT.glob("skills/**/SKILL.md")):
        rel = sk.relative_to(ROOT)
        fm = parse_frontmatter(sk.read_text(errors="replace"))
        if fm is None:
            err(f"{rel}: missing/unterminated YAML frontmatter")
            continue
        name, desc = fm.get("name", ""), fm.get("description", "")
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) or len(name) > 64:
            err(f"{rel}: invalid name {name!r} (lowercase-hyphen, <=64)")
        if name and name != sk.parent.name and "skills/alpaca/" not in str(rel):  # alpaca vendors prefixed names
            err(f"{rel}: name {name!r} != directory {sk.parent.name!r}")
        if not desc:
            err(f"{rel}: empty description")
        names.setdefault(name, []).append(str(rel))
    # duplicates only matter within what is linked; vendored sets may reuse names
    # Symlinks anywhere in tracked tree must resolve inside the repo.
    tracked = subprocess.run(["git", "ls-files", "-s"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    for line in tracked.splitlines():
        mode, _, _, path = line.split(None, 3)
        if mode != "120000":
            continue
        p = ROOT / path
        target = Path(os.path.realpath(p))
        if not target.exists():
            err(f"{path}: broken symlink -> {os.readlink(p)}")
        elif ROOT not in target.parents:
            err(f"{path}: symlink escapes repo -> {os.readlink(p)}")
    # marketplace paths exist and each has SKILL.md
    m = load_marketplace()
    for p in exposed_paths(m):
        if not (ROOT / p / "SKILL.md").is_file():
            err(f"marketplace lists {p} but it has no SKILL.md")
    # marketplace + links are reproducible from the generator
    before = MARKET.read_text()
    links_before = sorted((str(x.relative_to(ROOT)), os.readlink(x)) for x in (ROOT / ".claude/skills").iterdir())
    r = subprocess.run([sys.executable, "-I", str(ROOT / "scripts/build_marketplace.py")], capture_output=True, text=True)
    if r.returncode:
        err(f"build_marketplace.py failed: {r.stderr.strip()[-300:]}")
    else:
        if MARKET.read_text() != before:
            err("marketplace.json is stale: run python3 scripts/build_marketplace.py and commit")
        links_after = sorted((str(x.relative_to(ROOT)), os.readlink(x)) for x in (ROOT / ".claude/skills").iterdir())
        if links_after != links_before:
            err(".claude/skills symlinks are stale: run python3 scripts/build_marketplace.py and commit")
    # Every tradermonty skill must be either exposed or explicitly excluded/opt-in (no silent additions).
    listed = {Path(p).name for p in exposed_paths(m) if "/tradermonty/" in p}
    excluded = build_excluded()
    for d in sorted((ROOT / "skills/tradermonty").iterdir()):
        if (d / "SKILL.md").exists() and d.name not in listed and d.name not in excluded:
            err(f"skills/tradermonty/{d.name} is neither exposed nor in EXCLUDE")


# ------------------------------------------------------------------- policy
def check_windows_script() -> None:
    ps = ROOT / "scripts/sync-skills.ps1"
    if not ps.is_file():
        err("scripts/sync-skills.ps1 missing (Windows fallback for symlinks)")
        return
    t = ps.read_text()
    for tok in ('"finx-$leaf"', '"alpaca-$leaf"', "finx-alpaca-paper", "-WithPaper", "Junction"):
        if tok not in t:
            err(f"sync-skills.ps1 must keep naming/exclusion rule of build_marketplace.py: missing {tok}")


def check_policy() -> None:
    mcp = json.loads((ROOT / ".mcp.json").read_text())
    servers = mcp.get("mcpServers", {})
    paper = servers.get("alpaca-trading-paper")
    if set(servers) - {"alpaca-data", "alpaca-trading-paper"} or "alpaca-data" not in servers:
        err(f".mcp.json servers must be 'alpaca-data' (+ optional 'alpaca-trading-paper'), got {sorted(servers)}")
    # The hosted paper server is OAuth over HTTP: pin it to the exact paper URL, no env/headers/secrets.
    if paper is not None and paper != {"type": "http", "url": "https://paper-api.alpaca.markets/mcp"}:
        err(f".mcp.json alpaca-trading-paper must be exactly the paper HTTP endpoint, got {paper!r}")
    for name, s in servers.items():
        if name == "alpaca-trading-paper":
            continue
        args = s.get("args", [])
        cmd = s.get("command")
        if cmd not in ("uvx", "npx"):
            err(f".mcp.json {name}: unexpected command {cmd!r}")
        pkg = next((a for a in args if not a.startswith("-")), "")
        if cmd == "uvx" and not re.fullmatch(r"[A-Za-z0-9._-]+==\d+(\.\d+)*", pkg):
            err(f".mcp.json {name}: uvx package must be pinned with == (got {pkg!r})")
        if cmd == "npx" and not re.fullmatch(r"(@[\w.-]+/)?[\w.-]+@\d+\.\d+\.\d+", pkg):
            err(f".mcp.json {name}: npx package must be pinned to exact x.y.z (got {pkg!r})")
        env = s.get("env", {})
        if env.get("ALPACA_PAPER_TRADE") != "true":
            err(f".mcp.json {name}: ALPACA_PAPER_TRADE must be the literal string 'true'")
        tools = set(env.get("ALPACA_TOOLSETS", "").split(","))
        bad = tools - {"stock-data", "options-data", "crypto-data", "news", "market-data", "assets"}
        if not tools or bad:
            err(f".mcp.json {name}: ALPACA_TOOLSETS must be data-only; offending: {sorted(bad) or 'empty'}")
        for k, v in env.items():
            if re.search(r"(KEY|SECRET|TOKEN)", k) and v != "${%s}" % k:
                err(f".mcp.json {name}: {k} must be an env reference, not a literal")
    # same constraints on the copy in mcp/
    if (ROOT / "mcp/alpaca-readonly.mcp.json").read_text() != (ROOT / ".mcp.json").read_text():
        err("mcp/alpaca-readonly.mcp.json differs from .mcp.json")
    required = {"place_*", "cancel_*", "replace_*", "close_*", "exercise_*"}
    for f in (".claude/settings.json", "mcp/settings.deny-orders.json"):
        deny = set(json.loads((ROOT / f).read_text()).get("permissions", {}).get("deny", []))
        have = {d.removeprefix("mcp__alpaca-data__") for d in deny if d.startswith("mcp__alpaca-data__")}
        for r in sorted(required - have):
            err(f"{f}: missing deny rule mcp__alpaca-data__{r}")
        settings = json.loads((ROOT / f).read_text())
        allow = settings.get("permissions", {}).get("allow", [])
        if any("alpaca" in a and re.search(r"place|cancel|replace|close|exercise|\*$", a) for a in allow):
            err(f"{f}: allow list must not grant Alpaca order tools or wildcards")
        if "bypassPermissions" in json.dumps(settings):
            err(f"{f}: must not set bypassPermissions")
    # excluded skills must not be linked, listed, or present in .claude/skills
    excluded = build_excluded()
    m = load_marketplace()
    for p in exposed_paths(m):
        if Path(p).name in excluded:
            err(f"excluded skill is exposed in marketplace: {p}")
    for x in (ROOT / ".claude/skills").iterdir():
        tgt = os.readlink(x)
        if Path(tgt).name in excluded or "/broker-api/" in tgt or x.name in excluded:
            err(f".claude/skills/{x.name} links an excluded skill ({tgt})")
        if re.search(r"paper-trading", tgt):
            err(f".claude/skills/{x.name}: paper-order skills must not be linked by default")
    if "finx-alpaca-paper" not in {pl["name"] for pl in m["plugins"]}:
        err("plugin finx-alpaca-paper must remain (opt-in) so paper-order skills stay isolated")
    # live Alpaca endpoint must never be set in config files
    for f in (".mcp.json", ".claude/settings.json", "mcp/alpaca-readonly.mcp.json"):
        if "api.alpaca.markets" in (ROOT / f).read_text() and "paper-api" not in (ROOT / f).read_text():
            err(f"{f}: references live Alpaca endpoint")


# ------------------------------------------------------------------ actions
def check_actions() -> None:
    """Supply-chain hygiene for GitHub Actions workflows."""
    wfs = sorted((ROOT / ".github" / "workflows").glob("*.y*ml"))
    if not wfs:
        err("no workflows found")
    for wf in wfs:
        rel = wf.relative_to(ROOT)
        text = wf.read_text()
        for m in re.finditer(r"^\s*-?\s*uses:\s*(\S+)", text, re.M):
            ref = m.group(1)
            if ref.startswith("./"):
                continue
            if not re.fullmatch(r"[\w.-]+/[\w./-]+@[0-9a-f]{40}", ref):
                err(f"{rel}: action not pinned to a full commit SHA: {ref}")
        if re.search(r"^\s*pull_request_target\s*:|^on:.*pull_request_target", text, re.M):
            err(f"{rel}: pull_request_target is not allowed")
        if not re.search(r"^permissions:", text, re.M):
            err(f"{rel}: missing top-level least-privilege `permissions:`")
        if re.search(r"write-all|^\s+(contents|actions|packages|id-token):\s*write", text, re.M):
            err(f"{rel}: write permissions are not allowed in CI (read-only repo checks)")
        if re.search(r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b", text):
            err(f"{rel}: pipe-to-shell install is not allowed")
        if re.search(r"secrets\.(?!GITHUB_TOKEN)", text):
            err(f"{rel}: workflows must not require secrets")
    if not (ROOT / ".github" / "dependabot.yml").exists():
        err(".github/dependabot.yml missing (needed to keep pinned action SHAs current)")


# --------------------------------------------------------------------- scan
RULES = {
    "dynamic-exec": re.compile(r"(?<![\w.])(eval|exec)\s*\(|__import__\s*\(|\bcompile\s*\(.*['\"]exec['\"]"),
    "shell-exec": re.compile(r"os\.system\s*\(|os\.popen\s*\(|shell\s*=\s*True|subprocess\.\w+\(\s*f?['\"]"),
    "pipe-to-shell": re.compile(r"(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba|z)?sh\b"),
    "unsafe-deserialize": re.compile(r"pickle\.loads?\(|marshal\.loads?\(|yaml\.load\((?![^)]*Safe)"),
    "runtime-install": re.compile(r"pip3?\s+install|npm\s+(i|install)\b|npx\s|uvx\s|apt(-get)?\s+install"),
    "claude-config-write": re.compile(r"(~|\$HOME|expanduser\(['\"]~)/?\.claude|Path\.home\(\)\s*/\s*['\"]\.claude"),
    "order-placement": re.compile(r"submit_order|place_order|create_order|/v2/orders|cancel_order|replace_order|close_position|exercise_option|TradingClient\("),
    "open-browser": re.compile(r"webbrowser\.|xdg-open|\bopen\s+https?://"),
    "secret-file-read": re.compile(r"\.env\b|id_rsa|\.aws/credentials|\.ssh/"),
}
HOST_RE = re.compile(r"https?://([A-Za-z0-9.-]+\.[A-Za-z]{2,})")
# Hosts the vendored research skills are known/expected to call (data providers, docs).
HOST_ALLOW = {
    "financialmodelingprep.com", "site.financialmodelingprep.com", "www.cmegroup.com", "finviz.com",
    "elite.finviz.com", "raw.githubusercontent.com", "tradermonty.github.io", "github.com",
    "www.sec.gov", "whalewisdom.com", "www.dataroma.com", "data.alpaca.markets",
    "paper-api.alpaca.markets", "status.alpaca.markets", "finance.yahoo.com", "seekingalpha.com",
    "www.ice.com", "www.cboe.com", "docs.astral.sh", "example.com", "example.test", "example.invalid",
    "alpaca.markets", "docs.alpaca.markets", "x.com",
}
CODE_EXT = {".py", ".sh", ".bash", ".js", ".mjs", ".ts", ".rb", ".pl", ".ps1"}


def scan_files():
    m = load_marketplace()
    for p in exposed_paths(m):
        base = ROOT / p
        for f in sorted(base.rglob("*")):
            if not f.is_file() or "tests" in f.relative_to(base).parts or f.name.startswith("test_"):
                continue
            if f.suffix in CODE_EXT or f.name == "SKILL.md" or os.access(f, os.X_OK):
                yield f


def run_scan(update: bool) -> None:
    found: dict[str, int] = {}
    for f in scan_files():
        rel = str(f.relative_to(ROOT))
        text = f.read_text(errors="replace")
        is_code = f.suffix in CODE_EXT or os.access(f, os.X_OK)
        for rule, rx in RULES.items():
            if rule in ("order-placement",) or is_code:  # order code is flagged in docs too
                n = len(rx.findall(text))
                if n:
                    found[f"{rel}::{rule}"] = n
        if is_code:
            for h in set(HOST_RE.findall(text)):
                if h not in HOST_ALLOW:
                    found[f"{rel}::host:{h}"] = 1
        if b"\x00" in f.read_bytes()[:4096] and is_code:
            found[f"{rel}::binary-in-code"] = 1
    if update:
        BASELINE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE.write_text(json.dumps(dict(sorted(found.items())), indent=1) + "\n")
        print(f"baseline written: {len(found)} reviewed findings")
        return
    base = json.loads(BASELINE.read_text()) if BASELINE.exists() else {}
    new = {k: v for k, v in found.items() if v > base.get(k, 0)}
    for k, v in sorted(new.items()):
        err(f"new risky pattern (not in reviewed baseline): {k} x{v}")
    stale = [k for k in base if k not in found]
    if stale:
        print(f"note: {len(stale)} baseline entries no longer occur (refresh with --update-baseline)")
    print(f"scan: {len(found)} findings, {len(base)} baselined, {len(new)} new")


def main() -> int:
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("structure", "all"):
        check_structure()
    if cmd in ("policy", "all"):
        check_policy()
        check_windows_script()
    if cmd in ("actions", "all"):
        check_actions()
    if cmd in ("scan", "all"):
        run_scan("--update-baseline" in sys.argv)
    print("FAILED" if errors else "OK", f"({len(errors)} errors)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
