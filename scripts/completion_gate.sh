#!/usr/bin/env bash
# completion_gate.sh — green-claim gate for one *_ynh repo (anti-cheat.md,
# audit-trail section, scripted). MUST failures exit 1:
#   1. forbidden fix patterns: || true, set +e, expect_return_code,
#      test-disabling keys, harness/environment sniffing markers.
#   2. stale green: newest package_check artifact (verdict.json,
#      results_*.json, full_log_*.log) must be NEWER than every
#      manifest.toml / tests.toml / scripts/** / conf/** file, and the
#      worktree free of their modifications.
#   3. doc/DESIGN.md present and template-complete (references/design.md):
#      all three H2 sections, all thirteen Decisions slots, and every
#      ../file#Lx-Ly citation resolves to an existing file within its EOF.
# ADVISORY (CHECK, exit 0): artifacts absent — final pre-report runs must
# use --require-artifact so an absent/untouched harness flips the exit.
# Full definition of done (linter, logo geometry, PII, comments) lives in
# the per-run checklist: verify_conformance.py, comment_cleanup.py,
# pii_gate.sh — this gate covers only what scripts can prove about the
# green CLAIM itself.
# Usage: completion_gate.sh [repo-dir] [--package-check-dir DIR]
#                           [--require-artifact]
# Exit: 0 = pass, 1 = MUST failure.
set -u
usage() { grep '^# ' "$0" | sed 's/^# //'; }
[[ "${1:-}" == "--help" ]] && { usage; exit 0; }

repo=${1:-.}
pcheck=""
require_artifact=0
prev=""
for a in "$@"; do
  [[ "$prev" == "--package-check-dir" ]] && pcheck=$a
  prev=$a
done
for a in "$@"; do
  case "$a" in --require-artifact) require_artifact=1 ;; esac
done

fails=0
note() { printf 'FAIL  %s\n' "$1"; fails=$((fails+1)); }
warn() { printf 'CHECK %s\n' "$1"; }

[[ -d $repo ]] || { echo "not a dir: $repo" >&2; exit 1; }
# absolutize before cd: user-relative --package-check-dir is relative to
# the LAUNCH cwd, not the repo (first real probe caught this)
repo=$(cd "$repo" && pwd)
[[ -n $pcheck && -d $pcheck ]] && pcheck=$(cd "$pcheck" && pwd)
cd "$repo" || exit 1
d=$pcheck
[[ -z $d ]] && d=$(ls -d "$repo"/../package_check 2>/dev/null || true)

# --- 1. forbidden fix patterns -------------------------------------------
if [[ -d scripts ]]; then
  hits=$(grep -nE '\|\|[[:space:]]+true([[:space:]]|$|\||\)|;|&)' \
        scripts/install scripts/remove scripts/upgrade scripts/backup \
        scripts/restore scripts/change_url 2>/dev/null || true)
  [[ -n "$hits" ]] && note "forbidden '|| true' masking (anti-cheat): $hits"
  hits=$(grep -nE '^[[:space:]]*set[[:space:]]+[-+]?e' scripts/* 2>/dev/null || true)
  [[ -n "$hits" ]] && note "'set +e' exit-code masking: $hits"
  hits=$(grep -n 'expect_return_code' tests.toml scripts/* 2>/dev/null || true)
  # advisory, not MUST: asserting a legit 401 on a protected endpoint is
  # normal hygiene (official gitea_ynh) — invented-vs-proven needs judgment,
  # which is exactly what this gate must NOT fake
  [[ -n "$hits" ]] && warn "expect_return_code present — per anti-cheat the response must be proven upstream behavior, cite it in report/DESIGN: $hits"
  hits=$(grep -nE '^[[:space:]]*(only|exclude)[[:space:]]*=' tests.toml 2>/dev/null || true)
  [[ -n "$hits" ]] && warn "tests.toml test-disabling key — enumerate included/excluded + why in the report: $hits"
  hits=$(grep -rnE '/dev/lxd|/dev/incus|lxc-info|is_container|YNH_DEV' scripts/ 2>/dev/null || true)
  [[ -n "$hits" ]] && note "harness/environment sniffing (deepest cheat class): $hits"
fi

# --- PII sweep of the PACKAGE tree (rule 8). Patterns live OUTSIDE the
# skill repo (mode 600); when absent on a foreign machine this stays silent,
# matching pii_gate.sh's external-pattern design.
pat=${PII_PATTERNS_FILE:-/root/.pii_patterns}
if [[ -r $pat ]]; then
  while IFS= read -r p; do
    [[ -z $p || $p == '#'* ]] && continue
    hits=$(grep -rnE "$p" --exclude-dir=.git . 2>/dev/null | head -3 || true)
    [[ -n $hits ]] && note "PII pattern hit in shipped tree (rule 8): $(echo "$hits" | head -1 | cut -c1-120)"
  done < "$pat"
fi

# --- stale-green: verdict applies only to the tree at launch ----------
art=""
if [[ -n $d && -d $d ]]; then
  art=$(ls -t "$d"/verdict.json "$d"/results_*.json "$d"/full_log_*.log 2>/dev/null | head -1 || true)
fi
if [[ -z $art ]]; then
  if (( require_artifact )); then
    note "--require-artifact set but no package_check artifact found (--package-check-dir?)"
  else
    warn "no package_check artifact found — green claims are unscripted"
  fi
else
  # artifact IDENTITY: shared package_check dirs get overwritten by any
  # package; certifying green against a foreign log is the trap workflow.md
  # warns about — prove line-0 names THIS repo before trusting mtime math.
  ident=$(sed -n '1p' "$art" | sed -n 's/^Testing package //p')
  if [[ -n $ident ]]; then
    [[ $ident != "$repo" && $ident != "$repo/" ]] && \
      note "green artifact is FOREIGN: $art line-0 'Testing package $ident' != repo $repo — rerun package_check FOR this tree"
  else
    warn "artifact $art has no 'Testing package' line-0 — identity unverifiable"
  fi
  art_mtime=$(stat -c %Y "$art")
  while IFS= read -r f; do
    [[ -f $f ]] || continue
    (( $(stat -c %Y "$f") > art_mtime )) && \
      note "tree edited after green run ($(basename "$art")): $f — rerun before claiming green"
  done < <(find manifest.toml tests.toml scripts conf -type f 2>/dev/null)
  if git rev-parse --git-dir >/dev/null 2>&1; then
    dirty=$(git status --porcelain -- manifest.toml tests.toml scripts conf 2>/dev/null)
    [[ -n "$dirty" ]] && warn "uncommitted changes in tested set (verdict hash vs final commit is yours to check): $dirty"
  fi
  printf 'INFO  newest harness artifact: %s\n' "$art"
fi

if [[ -f doc/DESIGN.md ]]; then
  miss=""
  for h in "## Lifecycle" "## Decisions" "## Don't break"; do
    grep -qF "$h" doc/DESIGN.md || miss="$miss $h"
  done
  for s in Source Runtime Services Storage Auth Email Path Ports/firewall Scheduler Migration Sandboxing Backup Admin-surface; do
    grep -qF "**$s:**" doc/DESIGN.md || miss="$miss **$s:**"
  done
  [[ -n $miss ]] && note "doc/DESIGN.md incomplete vs template (missing:$miss)"
  badcites=$(python3 - <<'PY'
import re, os
bad = []
text = open("doc/DESIGN.md").read()
for label, path, a, b in re.findall(
        r"\[([^\]]+)\]\((\.\./[^)#]+)#L(\d+)(?:-L(\d+))?\)", text):
    p = os.path.normpath(os.path.join("doc", path))
    if not os.path.exists(p):
        bad.append("%s -> %s: file missing" % (label, path))
        continue
    n = sum(1 for _ in open(p, "rb"))
    hi = int(b or a)
    if hi > n:
        bad.append("%s -> %s#L%d: past EOF (%d lines)" % (label, path, hi, n))
print("; ".join(bad))
PY
)
  [[ -n $badcites ]] && note "doc/DESIGN.md broken citation(s) — grep-verify ranges: $badcites"
else
  note "doc/DESIGN.md absent — maintainer map required before the green claim (references/design.md)"
fi

if (( fails )); then
  echo "COMPLETION GATE: $fails MUST failure(s)"
  exit 1
fi
echo "COMPLETION GATE: pass (advisories above, if any)"
