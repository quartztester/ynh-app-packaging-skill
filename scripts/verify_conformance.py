#!/usr/bin/env python3
"""example_ynh structural conformance verifier for *_ynh package repos.

Checks per repo: script file set + git modes; banner bytes (# + 49 '=');
banner title casing (ALL-CAPS ASCII); canonical heads (IMPORT GENERIC HELPERS
first banner; 'source _common.sh'; '../settings/scripts/_common.sh' + its
Keep-comment in backup/restore; config sources helpers only); END OF SCRIPT
trailer in the six lifecycle scripts; bash -n on every script; required
template files; [integration].helpers_version pinned to "2.1" on
packaging_format=2 manifests; every ynh_* helper called in code (not in
comments) exists in the local /usr/share/yunohost/helpers.v2.1.d (skipped
with INFO on non-YunoHost hosts).

MUST (exit 1): file set, modes, shebang, bash -n, helpers_version pin,
hallucinated helpers, config sourcing ../settings. These predict breakage.
STYLE (reported, exit 0): banner order/length/casing, head sources,
Keep-comment, END OF SCRIPT trailer — template furniture. Fleet ground
truth (454 level-8 repos, 2026-11): nextcloud, umami, sharkey all deviate
on STYLE items while solidly level-8; only MUST items correlate with
actual failures.

NOT covered — do manually: PNG/logo validity, PII sweep, package_linter.

Usage: verify_conformance.py [--upstream-src DIR] [--strict-upstream]
                             <repo-dir> [<repo-dir> ...]
       --upstream-src DIR: also CHECK conf/ template keys (toml/ini/json/
       yaml, env-style matched first against upstream .env-example key
       contract) against DIR = upstream source checked out at the pinned
       release tag. The linter cannot catch an invented key an upstream
       writer accepts silently (workflow step 2); this flags keys whose tokens
       appear nowhere in upstream code. Advisory CHECK lines by default
       (false positives are format quirks, not breakage); --strict-upstream
       promotes them to MUST.
       An argument dir with no scripts/ or manifest.toml is scanned as a
       parent directory of repos.
Exit:  0 = all clean, 1 = issues found (printed per repo).
Ground truth = a fresh example_ynh clone; if upstream changes, update the
constants below from it, not from memory.
"""
import re
import subprocess
import sys
from pathlib import Path

BANNER = "#" + "=" * 49
KEEP = ("# Keep this path for calling _common.sh inside the execution's context "
        "of backup and restore scripts")
HELPERS_SRC = "source /usr/share/yunohost/helpers"
COMMON_SRC = "source _common.sh"
COMMON_BR_SRC = "source ../settings/scripts/_common.sh"
LIFECYCLE = ("install", "remove", "upgrade", "backup", "restore")
SIX = LIFECYCLE + ("change_url",)
TITLE_OK = re.compile(r"^#[ ]?[A-Z0-9][A-Z0-9 ,&'()/+.:\"~_-]*$")
INLINE_BANNER = re.compile(r"^#\s*=+ .+ =+\s*$")

# README_fr.md dropped 2026-11: upstream readme_generator now deletes README_*.md
# as legacy (verified: 8/8 recently-pushed catalog apps ship only README.md)
REQUIRED_FILES = ("README.md", "LICENSE", "tests.toml",
                  "manifest.toml", ".gitignore",
                  "doc/DESCRIPTION.md", "doc/DESCRIPTION_fr.md")
INFO_FILES = ("doc/ADMIN.md", "doc/ADMIN_fr.md", "conf", ".github/ISSUE_TEMPLATE.md")


def is_banner(line):
    return line.startswith("#") and line != "#" and set(line[1:]) == {"="}


def parse(path):
    """-> (lines, titles, bad_banner_lines, inline_banners)."""
    lines = path.read_text(errors="replace").splitlines()
    bad_len, inline = [], []
    for n, ln in enumerate(lines, 1):
        if is_banner(ln):
            if len(ln) != 50:
                bad_len.append((n, len(ln)))
        elif INLINE_BANNER.match(ln):
            inline.append(n)
    titles = []
    i = 0
    while i < len(lines):
        # banner triples: open / title / close
        if is_banner(lines[i]) and i + 2 < len(lines) and is_banner(lines[i + 2]):
            titles.append((i + 2, lines[i + 1].strip()))
            i += 3
            continue
        i += 1
    return lines, titles, bad_len, inline


def available_helpers():
    """-> set of helper names defined in the local helpers.v2.1.d, or None."""
    hdir = Path("/usr/share/yunohost/helpers.v2.1.d")
    if not hdir.is_dir():
        return None
    names = set()
    for f in sorted(hdir.iterdir()):
        if f.is_file():
            names |= set(re.findall(r"^((?:_)?ynh_[a-z0-9_]+)\(\)",
                                    f.read_text(errors="replace"), re.M))
    return names


UPSTREAM_CODE_EXT = (".go", ".py", ".js", ".ts", ".rs", ".java", ".rb",
                     ".php", ".c", ".h", ".cpp", ".cs", ".kt", ".ex", ".exs")
UPSTREAM_SKIP_DIRS = {"node_modules", "vendor", "dist", "build", ".git",
                      "docs", "doc", "examples", "example", "testdata",
                      "test", "tests", "spec", "migrations"}
CONF_KEY_RES = {
    ".toml": re.compile(r"^([A-Za-z_][A-Za-z0-9_.\-]*)\s*=", re.M),
    ".ini": re.compile(r"^([A-Za-z_][A-Za-z0-9_.\-]*)\s*=", re.M),
    ".cfg": re.compile(r"^([A-Za-z_][A-Za-z0-9_.\-]*)\s*=", re.M),
    ".json": re.compile(r'"([A-Za-z_][A-Za-z0-9_.\-]*)"\s*:'),
    ".yaml": re.compile(r"^\s+([A-Za-z_][A-Za-z0-9_.\-]*):(?!\s*\{)", re.M),
    ".yml": re.compile(r"^\s+([A-Za-z_][A-Za-z0-9_.\-]*):(?!\s*\{)", re.M),
}


def upstream_code_tokens(src):
    """-> (code_tokens, env_tokens) lowercased identifier multisets from
    upstream. code: source files (+ .example). env: keys of upstream
    .env-style example files — the authoritative contract for env templates.
    skip: proven too coarse (config samples, docs) — tighten only on a
    demonstrated false-positive class, never preemptively."""
    from collections import Counter
    toks, env_toks = Counter(), Counter()
    for f in src.rglob("*"):
        if not f.is_file() or set(f.parts) & UPSTREAM_SKIP_DIRS:
            continue
        name = f.name.lower()
        if ".env" in name and ("example" in name or "sample" in name or "dist" in name):
            env_toks.update(m.lower() for m in re.findall(
                r"^([A-Za-z_][A-Za-z0-9_]*)\s*=", f.read_text(errors="replace"), re.M))
        if f.suffix not in UPSTREAM_CODE_EXT and not name.endswith(".example"):
            continue
        toks.update(t for t in re.findall(r"[a-z][a-z0-9_]+",
                                          f.read_text(errors="replace").lower()))
    return toks, env_toks


ENV_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=", re.M)


def _is_env_template(f):
    n = f.name.lower()
    return n.startswith(".env") or n.startswith("env") or n.endswith(".env") \
        or n.endswith(".env.template") or n.endswith(".env.j2")


def conf_template_keys(repo):
    """-> [(relpath, key, token_kind)] for conf/ templates of formats we
    parse. env templates match against the upstream .env-example key
    contract first (env), code identifiers second."""
    out = []
    for f in sorted((repo / "conf").rglob("*")) if (repo / "conf").is_dir() else []:
        if not f.is_file():
            continue
        rel = f"conf/{f.relative_to(repo / 'conf')}"
        text = f.read_text(errors="replace")
        if _is_env_template(f):
            kind, rx = "env", ENV_KEY_RE
        else:
            kind, rx = "code", CONF_KEY_RES.get(f.suffix)
        if not rx:
            continue
        for m in rx.findall(text):
            if "{{" not in m and "{%" not in m:
                out.append((rel, m, kind))
    return out


def upstream_key_checks(repo, tokens, env_tokens):
    """-> list of 'conf/x.toml key 'a.b' unseen in upstream source' strings.
    Tier 1: exact identifier token (env kind checks the upstream .env
    contract first). Tier 2: token embedded in a longer identifier
    (listen_addr vs ListenAddr/listenaddr)."""
    out = []
    seen = set()
    blob = None
    for rel, key, kind in conf_template_keys(repo):
        if (rel, key, kind) in seen:
            continue
        seen.add((rel, key, kind))
        parts = [p for p in re.split(r"[._-]+", key.lower()) if len(p) >= 3]
        if not parts:
            continue
        tokmap = env_tokens if kind == "env" else tokens
        if all(tokmap.get(p) for p in parts) or (kind == "env" and all(tokens.get(p) for p in parts)):
            continue
        if blob is None:
            blob = "|" + "|".join(t for t in tokens if len(t) >= 3) + "|"
        # tier 2 = whole-key join only (listen_addr ~ token 'listenaddr' or
        # 'listen.address'); per-part substring is useless — parts like
        # 'key'/'port' embed in almost any token (linkstack probe)
        whole = [key.lower(), key.lower().replace(".", ""),
                 key.lower().replace("_", "").replace("-", "")]
        if any(w in blob for w in set(whole) if len(w) >= 5):
            continue
        out.append(f"{rel} key '{key}' unseen in upstream source")
    return out


def audit(repo, helpers=None):
    issues, styles, infos = [], [], []
    sdir = repo / "scripts"

    for name in LIFECYCLE + ("_common.sh",):
        if not (sdir / name).is_file():
            issues.append(f"scripts/{name} missing")
    for name in ("change_url", "config"):
        if not (sdir / name).is_file():
            infos.append(f"scripts/{name} absent (optional upstream)")
    for rel in REQUIRED_FILES:
        if not (repo / rel).exists():
            issues.append(f"{rel} missing")
    for rel in INFO_FILES:
        if not (repo / rel).exists():
            infos.append(f"{rel} absent")

    # [integration].helpers_version must pin "2.1" — without it a
    # packaging_format=2 app silently loads the dead 2.0 helpers
    # (fleet audit 2026-10: 28/183 top-star catalog repos lack the pin).
    mpath = repo / "manifest.toml"
    if mpath.is_file():
        mtxt = mpath.read_text(errors="replace")
        if not re.search(r"^packaging_format\s*=\s*2", mtxt, re.M):
            infos.append("manifest not packaging_format 2 (helpers_version gate skipped)")
        else:
            # stop at the next section header at line start — a bare [^\[]*
            # stops at the first '[' inside any array value, so
            # architectures = [...] before helpers_version = false-missing
            # (latent order-dependency; catalog manifests sampled 2026-11-17
            # all order helpers_version first)
            sec = re.search(r"^\[integration\].*?(?=^\[|\Z)", mtxt, re.M | re.S)
            hv = re.search(r'^helpers_version\s*=\s*"([^"]+)"',
                           sec.group(0) if sec else mtxt, re.M)
            if not hv:
                issues.append('manifest.toml [integration] missing helpers_version = "2.1"')
            elif hv.group(1) != "2.1":
                issues.append(f'manifest.toml pins helpers_version = "{hv.group(1)}" (want "2.1")')

    # script modes: git index when available, stat otherwise
    modes = {}
    if (repo / ".git").exists():
        out = subprocess.run(["git", "-C", str(repo), "ls-files", "-s", "scripts"],
                             capture_output=True, text=True).stdout
        for row in out.splitlines():
            meta, path = row.split("\t", 1)
            modes[path] = int(meta.split()[0], 8)

    def executable(rel):
        if rel in modes:
            return bool(modes[rel] & 0o111)
        return bool((repo / rel).stat().st_mode & 0o111)

    for name in LIFECYCLE:
        rel = f"scripts/{name}"
        if (repo / rel).is_file() and not executable(rel):
            issues.append(f"{rel} not executable (want 755)")
    for name in ("_common.sh", "change_url", "config"):
        rel = f"scripts/{name}"
        if (repo / rel).is_file() and executable(rel):
            issues.append(f"{rel} executable (want 644)")

    # functions defined inside this repo's own scripts are not hallucinations
    repo_defined = set()
    for script in sorted(sdir.glob("*")):
        if script.is_file() and not script.name.startswith("."):
            repo_defined |= set(re.findall(r"^((?:_)?ynh_[a-z0-9_]+)\(\)",
                                           script.read_text(errors="replace"), re.M))

    for script in sorted(sdir.glob("*")):
        if not script.is_file() or script.name.startswith("."):
            continue
        name = script.name
        # only bash files are bash-checked; data files in scripts/
        # (.sql/.json/…) are not template furniture (gitea_ynh probe)
        if name not in SIX + ("_common.sh",) and not name.endswith(".sh"):
            infos.append(f"scripts/{name}: non-bash file in scripts/, bash checks skipped")
            continue
        lines, titles, bad_len, inline = parse(script)
        tvals = [t for _, t in titles]
        for n, ln in bad_len:
            styles.append(f"scripts/{name}:{n} banner length {ln} (want 50)")
        for n in inline:
            styles.append(f"scripts/{name}:{n} one-line '# ==== X ====' banner")
        for n, t in titles:
            if not TITLE_OK.match(t):
                styles.append(f"scripts/{name}:{n} title not ALL-CAPS ASCII: {t!r}")
        if lines and not lines[0].startswith("#!"):
            issues.append(f"scripts/{name} no shebang on line 1")

        head = "\n".join(lines[:15])
        if name in SIX:
            if not tvals or tvals[0] != "# IMPORT GENERIC HELPERS":
                styles.append(f"scripts/{name} first banner "
                              f"{tvals[0] if tvals else '(none)'!r},"
                              f" want IMPORT GENERIC HELPERS")
            if "# END OF SCRIPT" not in tvals:
                styles.append(f"scripts/{name} no END OF SCRIPT trailer")
        if name in ("install", "remove", "upgrade", "change_url"):
            if COMMON_SRC not in head:
                styles.append(f"scripts/{name} no 'source _common.sh' in head")
        if name in ("backup", "restore"):
            if COMMON_BR_SRC not in head:
                styles.append(f"scripts/{name} no '../settings/scripts/_common.sh' source")
            for i, ln in enumerate(lines):
                if ln.strip() == COMMON_BR_SRC:
                    if i == 0 or lines[i - 1].strip() != KEEP:
                        styles.append(f"scripts/{name}:{i + 1} "
                                      f"source lacks Keep-comment above")
                    break
        if name == "config":
            if HELPERS_SRC not in head:
                issues.append(f"scripts/{name} no helpers source in head")
            # source _common.sh in config is sanctioned when the apply path
            # needs shared logic (official catalog precedent: grav, nextcloud,
            # my_webapp all do it); only the ../settings/ path is wrong there.
            if COMMON_BR_SRC in head:
                issues.append(f"scripts/{name} must NOT source ../settings/_common.sh")
        elif name != "_common.sh" and HELPERS_SRC not in head:
            issues.append(f"scripts/{name} no helpers source in head")

        rc = subprocess.run(["bash", "-n", str(script)],
                            capture_output=True, text=True)
        if rc.returncode:
            err = rc.stderr.strip().splitlines()
            issues.append(f"scripts/{name} bash -n: {err[-1] if err else 'syntax error'}")

        if helpers is not None:
            # comment lines are prose, not calls (fleet-lint lesson: prose
            # like "Hence ynh_backups calls ..." was a false hallucination)
            code_only = "\n".join(ln for ln in lines if not ln.lstrip().startswith("#"))
            called = set(re.findall(r"(?<![\w/.@=\"-])(ynh_[a-z0-9_]+)(?![\w.])",
                                    code_only))
            for h in sorted(called - helpers - repo_defined):
                issues.append(f"scripts/{name} calls unknown helper {h}()")
    return issues, styles, infos


def main():
    args = sys.argv[1:]
    upstream_src, strict_up = None, False
    if "--upstream-src" in args:
        i = args.index("--upstream-src")
        if i + 1 >= len(args):
            print("--upstream-src needs a DIR argument", file=sys.stderr)
            return 1
        upstream_src = Path(args[i + 1])
        del args[i:i + 2]
    if "--strict-upstream" in args:
        strict_up = True
        args.remove("--strict-upstream")
    if not upstream_src or not upstream_src.is_dir():
        if upstream_src:
            print(f"--upstream-src {upstream_src} not a dir", file=sys.stderr)
            return 1
    else:
        print(f"upstream-key CHECK against {upstream_src} "
              f"({'strict' if strict_up else 'advisory'})")
    roots = [Path(a) for a in args] or [Path.cwd()]
    repos = []
    for root in roots:
        if (root / "scripts").is_dir() or (root / "manifest.toml").is_file():
            repos.append(root)
        elif root.is_dir():
            repos += [c for c in sorted(root.iterdir())
                      if c.is_dir() and (c / "scripts").is_dir()]
        else:
            print(f"skip {root}: not a dir", file=sys.stderr)
    bad = 0
    helpers = available_helpers()
    tokens, env_tokens = upstream_code_tokens(upstream_src) if upstream_src else (None, None)
    for repo in repos:
        issues, styles, infos = audit(repo, helpers)
        checks = upstream_key_checks(repo, tokens, env_tokens) if tokens else []
        if strict_up:
            issues += checks
        for msg in checks:
            if not strict_up:
                print(f"CHECK {repo.name}: {msg}")
        for msg in infos:
            print(f"INFO  {repo.name}: {msg}")
        for msg in styles:
            print(f"STYLE {repo.name}: {msg}")
        if issues:
            bad += 1
            print(f"FAIL  {repo.name} ({len(issues)} issues)")
            for msg in issues:
                print(f"  - {msg}")
        else:
            print(f"OK    {repo.name}")
    print(f"\n{len(repos) - bad}/{len(repos)} repos conformant (STYLE notes above are advisory)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
