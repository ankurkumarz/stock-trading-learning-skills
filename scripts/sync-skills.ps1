# Windows: make .claude/skills/finx-* work without symlink support.
# Replaces the committed symlinks (plain text files when core.symlinks=false) with
# directory junctions (no admin / Developer Mode needed). Project-local only.
# Usage (from repo root):  powershell -ExecutionPolicy Bypass -File scripts\sync-skills.ps1 [-WithPaper]
# Same rules as scripts/build_marketplace.py: finx- prefix, alpaca skills get finx-alpaca-,
# paper-order plugin (finx-alpaca-paper) skipped unless -WithPaper. Re-run after every git pull.
param([switch]$WithPaper)
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$dest = Join-Path $root '.claude\skills'
$m = Get-Content (Join-Path $root '.claude-plugin\marketplace.json') -Raw | ConvertFrom-Json
New-Item -ItemType Directory -Force $dest | Out-Null
$n = 0
foreach ($pl in $m.plugins) {
  if ($pl.name -eq 'finx-alpaca-paper' -and -not $WithPaper) { continue }
  foreach ($p in $pl.skills) {
    $rel = $p -replace '^\./', ''
    $src = Join-Path $root ($rel -replace '/', '\')
    if (-not (Test-Path (Join-Path $src 'SKILL.md'))) { throw "missing SKILL.md: $src" }
    $leaf = Split-Path $rel -Leaf
    if ($rel -like '*/alpaca/*') { $leaf = "alpaca-$leaf" }
    $link = Join-Path $dest "finx-$leaf"
    if (Test-Path $link) {
      $it = Get-Item $link -Force
      if ($it.LinkType -eq 'Junction' -and $it.Target -contains $src) { $n++; continue }
      if ($it.PSIsContainer -and -not $it.LinkType) { Write-Host "skip (real dir): $link"; continue }
      Remove-Item $link -Force
    }
    New-Item -ItemType Junction -Path $link -Target $src | Out-Null
    $n++
  }
}
# keep git quiet about the replaced links; undo with: git update-index --no-skip-worktree <path>
git -C $root ls-files .claude/skills | ForEach-Object { git -C $root update-index --skip-worktree $_ }
Write-Host "linked $n skills into $dest. Restart Claude Code from $root and type /finx"
