#!/usr/bin/env python3
"""Skill self-check: reference integrity + optional PII scan.

1. Every references/<file>.md mentioned in any .md of the skill resolves on disk,
   both directions (mentioned-but-missing and on-disk-but-never-mentioned).
2. PII scan: regex patterns passed as --pii args, NEVER hardcoded — the skill
   files must not themselves contain the identifiers they guard against.

Usage:
  verify_skill_integrity.py <skill_dir> [--pii 'pattern1' --pii 'pattern2']
Exit code 1 on any finding; 0 + OK line when clean.
"""
import argparse
import glob
import os
import re
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("skill_dir", help="root of the skill (dir containing SKILL.md)")
    ap.add_argument("--pii", action="append", default=[],
                    help="regex to flag; repeatable, e.g. --pii 'somename' --pii 'bad\\.domain'")
    args = ap.parse_args()

    problems = []
    files = sorted(glob.glob(os.path.join(args.skill_dir, "**", "*.md"), recursive=True))
    if not files:
        sys.exit(f"no .md files under {args.skill_dir}")

    mentioned = set()
    on_disk = {os.path.basename(p)
               for p in glob.glob(os.path.join(args.skill_dir, "references", "*.md"))}
    pii = re.compile("|".join(args.pii), re.I) if args.pii else None

    for f in files:
        rel = os.path.relpath(f, args.skill_dir)
        with open(f, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for m in re.finditer(r"references/([A-Za-z0-9_.-]+\.md)", text):
            mentioned.add(m.group(1))
        if pii:
            for i, line in enumerate(text.splitlines(), 1):
                if pii.search(line):
                    problems.append(f"PII {rel}:{i}: {line.strip()[:90]}")

    for name in sorted(mentioned - on_disk):
        problems.append(f"MISSING reference mentioned but not on disk: {name}")
    for name in sorted(on_disk - mentioned):
        problems.append(f"ORPHAN reference on disk but never mentioned: {name}")

    # scripts, same both-ways rule: 3.25.6 recorded completion_gate.sh in
    # CHANGELOG + SKILL.md but never committed it — a dangling gate is worse
    # than none (agents believe the check ran).
    # the skill's OWN scripts have a stable naming shape (*_gate*.py|sh,
    # verify_*, comment_*, eval_*, pii_*); anything else named in prose is
    # upstream/core (package_linter.py, settings.py, sources.sh…). ORPHAN
    # runs disk-vs-naming so it needs no mention at all.
    OWN = re.compile(r"[a-z_]+_(?:gates?|cleanup|score|conformance|integrity)\.(?:py|sh)$")
    mentioned, dangling = set(), set()
    # SKILL.md + references only: CHANGELOG is history prose, not a contract
    for f in ([os.path.join(args.skill_dir, "SKILL.md")]
              + glob.glob(os.path.join(args.skill_dir, "references", "*.md"))):
        with open(f, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        mentioned |= set(re.findall(r"(?:scripts/)?([a-z_]+\.(?:py|sh))\b", text))
        dangling |= {n for n in re.findall(r"scripts/([a-z_]+\.(?:py|sh))\b", text)
                     if OWN.match(n)}
    scripts_disk = {os.path.basename(p)
                    for p in glob.glob(os.path.join(args.skill_dir, "scripts", "*"))
                    if os.path.isfile(p)}
    for name in sorted(dangling - scripts_disk):
        problems.append(f"MISSING script mentioned but not on disk: scripts/{name}")
    for name in sorted(n for n in scripts_disk if OWN.match(n) and n not in mentioned):
        problems.append(f"ORPHAN script on disk but never mentioned: {name}")

    # size budget (dedup policy 2026-10-28): keep per-reference load lean.
    # Budget = current accepted max (app-recipes.md, one file per app class,
    # grep-friendly) + small headroom; official-docs.md is exempt (doc index).
    BUDGET = 130
    counts = sorted(((sum(1 for _ in open(p, encoding="utf-8", errors="replace")),
                      os.path.basename(p))
                     for p in glob.glob(os.path.join(args.skill_dir, "references", "*.md"))),
                    reverse=True)
    print("reference sizes (lines): " + ", ".join(f"{n}:{c}" for c, n in counts))
    for c, n in counts:
        if c > BUDGET and n != "official-docs.md":
            problems.append(f"SIZE {n}: {c} lines > {BUDGET} budget (split or compress)")

    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print(f"OK: {len(mentioned)} references resolve both ways, "
          f"{len(files)} md files scanned, {len(args.pii)} PII patterns clean")


if __name__ == "__main__":
    main()
