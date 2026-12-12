#!/usr/bin/env bash
# Fallback to the plugin: symlink the vetted skills into a project's .claude/skills.
# Usage: scripts/sync-skills.sh /path/to/options-trading-agent [--with-paper]
# --with-paper also links the Alpaca skills that can submit PAPER orders (off by default).
set -euo pipefail
dest="${1:?target repo path}/.claude/skills"
here="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$dest"
python3 -I - "$here" "$dest" "${2:-}" <<'P'
import json, os, sys
here, dest, flag = sys.argv[1:]
m = json.load(open(f"{here}/.claude-plugin/marketplace.json"))
for pl in m["plugins"]:
    if pl["name"] == "finx-alpaca-paper" and flag != "--with-paper": continue
    for p in pl["skills"]:
        src = os.path.join(here, p); b = os.path.basename(p)
        b = "alpaca-" + b if "/alpaca/" in p else b
        link = os.path.join(dest, "finx-" + b)
        if os.path.lexists(link) and not os.path.islink(link):
            print("skip (exists, not a link):", link); continue
        if os.path.islink(link): os.remove(link)
        os.symlink(src, link)
print("linked into", dest)
P
