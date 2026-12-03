#!/usr/bin/env python3
"""Eval scorer: turns one packaging run's evidence into a scorecard line.

Usage: eval_score.py <repo_dir> [--check-log FILE] [--label NAME]
                     [--vm-total MB] [--notes TEXT]

Reads: package_check log (scenario pass/fail lines), verify_conformance.py
output for the repo, comment-vs-code ratio in scripts/, presence of
doc/DESIGN.md, and repo hygiene basics. Prints a compact scorecard + PASS/FAIL
against the eval rubric (references/eval-suite.md). Exit 0 = meets bar.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

BARE_PASS = re.compile(r"^\s*(pass|PASS|failure|FAIL|fail)\b[:\s]*([A-Za-z_.]+)", re.M)


def scenarios_from_log(text):
    """Return {scenario: True/False}. Tolerant of package_check format drift."""
    out = {}
    for verdict, name in BARE_PASS.findall(text):
        if name.lower().startswith(("install", "upgrade", "backup", "remove", "change_url")):
            out[name] = verdict.lower() == "pass"
    return out


def conformance(repo, skill_dir):
    script = skill_dir / "scripts" / "verify_conformance.py"
    r = subprocess.run([sys.executable, str(script), str(repo)],
                       capture_output=True, text=True)
    blob = r.stdout + r.stderr
    must = len(re.findall(r"^\s*(FAIL|MUST|ERROR)\b", blob, re.M))
    style = len(re.findall(r"^\s*(STYLE|NOTE)\b", blob, re.M))
    return must, style, blob


def comment_ratio(repo):
    code = comments = 0
    for f in sorted((Path(repo) / "scripts").glob("*")):
        if not f.is_file():
            continue
        for line in f.read_text(errors="replace").splitlines():
            s = line.strip()
            if not s or s.startswith("#!"):
                continue
            if s.startswith("#"):
                comments += 1
            else:
                code += 1
    return comments, code


def hygiene(repo):
    problems = []
    repo = Path(repo)
    if not (repo / "doc" / "DESIGN.md").exists():
        problems.append("no doc/DESIGN.md")
    for junk in ("AGENTS.md", "CLAUDE.md", "doc/ANALYSIS.md"):
        if (repo / junk).exists():
            problems.append(f"AI leftover {junk}")
    return problems


def comment_issues(repo):
    """Cheap proxies for the comment-discipline rules (skill 'code that
    outlives you'); each hit prints for human triage, not auto-fail."""
    issues, repo = [], Path(repo)
    narr = re.compile(r"\b(step \d|first,?|then,?|next,?|now we|we (then|now)|creating|loading|setting up|initializing|checking|installing|here we)\b", re.I)
    for f in sorted((repo / "scripts").rglob("*")) + sorted((repo / "conf").rglob("*")):
        if not (f.is_file() and (f.suffix in (".sh", ".py", ".js", ".conf", ".service") or f.name in ("install", "remove", "upgrade", "backup", "restore"))):
            continue
        for i, line in enumerate(f.read_text(errors="ignore").splitlines(), 1):
            s = line.strip()
            if not s.startswith("#") or s.startswith("#!") or s.startswith("#=") or s.startswith(";;"):
                continue
            body = s.lstrip("#").strip()
            if len(body) < 4:
                continue
            if narr.search(body):
                issues.append(f"{f.relative_to(repo)}:{i}: narration? '{body[:60]}'")
            if len(body) > 160:
                issues.append(f"{f.relative_to(repo)}:{i}: essay comment ({len(body)} chars)")
    return issues


def scorecard(repo, log_text, label):
    repo = Path(repo)
    must, style, _ = conformance(repo, Path(__file__).resolve().parent.parent)
    comments, code = comment_ratio(repo)
    issues = comment_issues(repo)
    scen = scenarios_from_log(log_text) if log_text else {}
    basic_ok = any(k.startswith("install.basic") and v for k, v in scen.items())
    rows = [
        f"label: {label}",
        f"install.basic: {'PASS' if basic_ok else ('MISSING' if not scen else 'FAIL')}",
        f"scenarios: " + (", ".join(f"{k}={'pass' if v else 'fail'}" for k, v in sorted(scen.items())) or "no log given"),
        f"conformance MUST failures: {must} | STYLE notes: {style}",
        f"scripts comments/code: {comments}/{code} ({comments/(code+1e-9):.2f})",
        f"comment discipline issues: {len(issues)}" + (" (human triage; do not mass-delete to please the scorer)" if issues else ""),
        f"hygiene: {'; '.join(hygiene(repo)) or 'clean'}",
    ]
    rows += ["  " + i for i in issues[:10]]
    ok = must == 0 and (basic_ok or not log_text) and not hygiene(repo)
    rows.append(f"BAR: {'MEETS' if ok else 'BELOW'}")
    return ok, rows



DEMO_LOG = "Results:\n  pass install.basic\n  fail install.multi\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("repo", nargs="?", default=None)
    ap.add_argument("--check-log", default=None)
    ap.add_argument("--label", default="")
    ap.add_argument("--vm-total", type=int, help="peak RAM MB reported by package_check ('Peak RAM usage during this test')")
    ap.add_argument("--verdict-json", default=None, help='extracted verdict: {"linter": {...}, "install.nourl": "SUCCESS", ...} from the package_check stdout summary')
    ap.add_argument("--notes", default="")
    ap.add_argument("--demo", action="store_true", help="self-test the parser")
    a = ap.parse_args()
    if a.demo:
        s = scenarios_from_log(DEMO_LOG)
        assert s == {"install.basic": True, "install.multi": False}, s
        assert scenarios_from_log("Results:\n  PASS install.basic\n") == {"install.basic": True}
        print("demo: parser OK")
        return 0
    log_text = Path(a.check_log).read_text(errors="replace") if a.check_log else ""
    ok, rows = scorecard(a.repo, log_text, a.label or Path(a.repo).name)
    if a.verdict_json:
        import json as _json
        v = _json.loads(Path(a.verdict_json).read_text())
        for k, val in v.items():
            if k == "linter":
                rows.append(f"linter: {len(val.get('critical', []))} critical / {len(val.get('error', []))} error / {len(val.get('warning', []))} warning {val.get('warning') or ''}")
            elif val:
                rows.append(f"{k}: {val}")
    if a.vm_total is not None:
        rows.append(f"VM peak RAM: {a.vm_total} MB")
    if a.notes:
        rows.append(f"notes: {a.notes}")
    print("\n".join(rows))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
