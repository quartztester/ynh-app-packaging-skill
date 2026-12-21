#!/usr/bin/env python3
"""Polarity self-check for the skill's gates — run before every push.

Every gate must pass its own ground truth and fail a known deviant.
3.5.0 shipped a VENDORED regression that green runs missed because the
polarity fixtures lived only in /tmp; this file persists them.

Usage: python3 scripts/test_gates.py [example_ynh-dir]
Without example_ynh: comment_cleanup delta/absolute/vendored polarities.
With it: also verify_conformance MUST/STYLE polarities on live copies.
Exit 0 = all gates discriminate correctly."""
import os
import re
import shutil
import subprocess
import sys
import time
import tempfile
from pathlib import Path

HERE = Path(__file__).parent

TEMPLATE_INSTALL = "\n".join([
    "#!/bin/bash",
    "#=================================================",
    "# IMPORT GENERIC HELPERS",
    "#=================================================",
    "source _common.sh",
    "source /usr/share/yunohost/helpers",
    "",
    "# FIXME: template prose explaining the next block in detail",
    "# continues here because the template ships it",
    'ynh_script_progression "Installing..."',
    "",
    "#=================================================",
    "# END OF SCRIPT",
    "#=================================================",
    "",
])

WHYS = "\n".join([
    "# upstream hardcodes PORT so we template it",
    "# avoid chgrp: helper sets it",
    "# v2.1 has no final_path",
    "# sqlite needs the dir writable",
])

WALL = "\n".join("# " + l for l in [
    "This section handles the installation of the application on the",
    "target system. We start by provisioning the database because the",
    "app requires it to be present before the config files are rendered,",
    "and this is a common source of confusion for new packagers who",
    "expect the core to do it automatically, which it does not do here,",
    "so we do it ourselves instead of relying on any other mechanism",
    "that might exist in the platform, because that would be fragile",
    "and hard to debug in production environments later on.",
])

failures = []


def run(script, args):
    return subprocess.run([sys.executable, str(HERE / script)] + args,
                          capture_output=True, text=True)


def case(name, script, args, want):
    interp = ["bash"] if script.endswith(".sh") else [sys.executable]
    r = subprocess.run(interp + [str(HERE / script)] + args,
                       capture_output=True, text=True)
    if r.returncode != want:
        failures.append(f"FAIL {name}: exit {r.returncode}, want {want}\n{r.stdout}")


def comment_polarities(td):
    tmpl = td / "tmpl"
    ok = td / "ok"
    wall = td / "wall"
    for d in (tmpl, ok, wall):
        (d / "scripts").mkdir(parents=True)
        (d / "scripts" / "install").write_text(TEMPLATE_INSTALL)
    (tmpl / "tests.toml").write_text("# template comment\n")
    (ok / "scripts" / "install").write_text(TEMPLATE_INSTALL + WHYS + "\n")
    (wall / "scripts" / "install").write_text(TEMPLATE_INSTALL + WALL + "\n")
    # 12 comment lines / 1 code: blocks on density if the VENDORED entry
    # is lost — proves the upstream-vendored conf exemption
    (ok / "conf").mkdir()
    (ok / "conf" / "redis.conf").write_text(
        "".join(f"# upstream line {i}\n" for i in range(12)) + "bind 127.0.0.1\n")

    case("template alone, delta clean", "comment_cleanup.py",
         ["--baseline", str(tmpl), str(tmpl)], 0)
    case("template + why-one-liners, delta clean", "comment_cleanup.py",
         ["--baseline", str(tmpl), str(ok)], 0)
    case("vendored conf exempt (12/13 comments)", "comment_cleanup.py",
         ["--baseline", str(tmpl), str(ok)], 0)
    case("prose wall added, delta blocks", "comment_cleanup.py",
         ["--baseline", str(tmpl), str(wall)], 1)
    case("prose wall, absolute blocks", "comment_cleanup.py",
         [str(wall)], 1)


def conformance_polarities(td, example_ynh):
    pristine = td / "ynh_pristine"
    styled = td / "ynh_styled"
    broken = td / "ynh_broken"
    for dest in (pristine, styled, broken):
        shutil.copytree(example_ynh, dest,
                        ignore=shutil.ignore_patterns(".git"))
    # cosmetic-only deviation: lowercase banner title (STYLE) + first-banner
    # mismatch — must stay advisory
    s = (styled / "scripts" / "install").read_text()
    (styled / "scripts" / "install").write_text(
        s.replace("# IMPORT GENERIC HELPERS", "# import generic helpers", 1))
    # MUST deviation: required file missing (NOT README_fr.md — dropped from
    # REQUIRED_FILES 2026-11; readme_generator deletes README_*.md as legacy)
    (broken / "LICENSE").unlink()

    case("example_ynh conforms", "verify_conformance.py", [str(pristine)], 0)
    case("STYLE-only deviant still passes", "verify_conformance.py", [str(styled)], 0)
    case("MUST deviant (missing LICENSE) fails", "verify_conformance.py",
         [str(broken)], 1)


def upstream_key_polarities(td):
    upstream = td / "upstream"
    (upstream / "cmd").mkdir(parents=True)
    (upstream / "cmd" / "main.go").write_text(
        "package main\n\nvar ListenAddr string\nvar DataDir string\n")
    (upstream / ".env.example").write_text("LISTEN_ADDR=127.0.0.1\n")
    ok = td / "keys_ok"
    bad = td / "keys_bad"
    for d in (ok, bad):
        (d / "conf").mkdir(parents=True)
        (d / "manifest.toml").write_text("packaging_format = 2\n")
        (d / "conf" / "app.toml").write_text(
            'listen_addr = "{{ .port }}"\ndata_dir = "/var/lib/__APP__"\n')
    (bad / "conf" / "app.toml").write_text(
        (bad / "conf" / "app.toml").read_text() + "zzqqinventedkey = true\n")
    # env templates: contract = upstream .env-example keys; planted env-tier
    # fabrication must be flagged even though 'key' appears in code tokens
    (ok / "conf" / ".env.template").write_text(
        "LISTEN_ADDR=127.0.0.1\nZZQQ_MADE_UP_TOKEN=true\n")
    r = run("verify_conformance.py",
            ["--upstream-src", str(upstream), "--strict-upstream", str(ok)])
    if "ZZQQ_MADE_UP_TOKEN" not in r.stdout:
        failures.append("FAIL planted env key not flagged:\n" + r.stdout)
    if "key 'listen_addr'" in r.stdout:
        failures.append("FAIL contract-backed env key false-flagged:\n" + r.stdout)
    # fixture is not a full package — assert on the key-check output only
    r = run("verify_conformance.py",
            ["--upstream-src", str(upstream), "--strict-upstream", str(ok)])
    if re.search(r"unseen.*(listen_addr|data_dir)", r.stdout):
        failures.append("FAIL real keys flagged (false positive):\n" + r.stdout)
    case("fabricated key fails under --strict-upstream", "verify_conformance.py",
         ["--upstream-src", str(upstream), "--strict-upstream", str(bad)], 1)
    r = run("verify_conformance.py",
            ["--upstream-src", str(upstream), "--strict-upstream", str(bad)])
    if "zzqqinventedkey" not in r.stdout:
        failures.append("FAIL fabricated key not reported:\n" + r.stdout)


def _gate_repo(td, name, install):
    d = td / name
    (d / "scripts").mkdir(parents=True)
    (d / "scripts" / "install").write_text(install)
    (d / "scripts" / "install").chmod(0o755)
    (d / "manifest.toml").write_text("packaging_format = 2\n")
    (d / "tests.toml").write_text('[test]\n')
    (d / "doc").mkdir()
    slots = ("Source Runtime Services Storage Auth Email Path Ports/firewall "
             "Scheduler Migration Sandboxing Backup Admin-surface").split()
    (d / "doc" / "DESIGN.md").write_text(
        "## Lifecycle\n## Decisions\n## Don't break\n"
        + "".join(f"- **{s}:** standard\n" for s in slots)
        + "See [install L1-L2](../scripts/install#L1-L2).\n")
    return d


def completion_gate_polarities(td):
    clean = _gate_repo(td, "gate_ok", '#!/bin/bash\nynh_abort_if_errors\n')
    cheat = _gate_repo(td, "gate_cheat",
                       '#!/bin/bash\nynh_systemctl --command start || true\n')
    disable = _gate_repo(td, "gate_disable", '#!/bin/bash\ntrue\n')
    (disable / "tests.toml").write_text('[default]\nexclude = ["backup_restore"]\n')
    case("clean repo passes", "completion_gate.sh", [str(clean)], 0)
    case("'|| true' fails", "completion_gate.sh", [str(cheat)], 1)
    nodesign = _gate_repo(td, "gate_nodesign", '#!/bin/bash\nynh_abort_if_errors\n')
    shutil.rmtree(nodesign / "doc")
    case("missing doc/DESIGN.md fails", "completion_gate.sh", [str(nodesign)], 1)
    partdesign = _gate_repo(td, "gate_partdesign", '#!/bin/bash\nynh_abort_if_errors\n')
    (partdesign / "doc" / "DESIGN.md").write_text(
        (partdesign / "doc" / "DESIGN.md").read_text()
        .replace("- **Email:** standard\n", ""))
    case("slot-incomplete DESIGN.md fails", "completion_gate.sh", [str(partdesign)], 1)
    fakecite = _gate_repo(td, "gate_fakecite", '#!/bin/bash\nynh_abort_if_errors\n')
    with (fakecite / "doc" / "DESIGN.md").open("a") as fh:
        fh.write("Stale [x L9999-L9999](../scripts/install#L9999-L9999).\n")
    case("broken DESIGN citation fails", "completion_gate.sh", [str(fakecite)], 1)
    ident_ok = _gate_repo(td, "gate_ident_ok", '#!/bin/bash\nynh_abort_if_errors\n')
    pc = td / "gate_ident_pc"
    pc.mkdir()
    art = pc / "full_log_0.log"
    art.write_text(f"Testing package {ident_ok}\ninstall.basic: OK\n")
    os.utime(art, (time.time() + 1000, time.time() + 1000))
    case("own-package artifact passes", "completion_gate.sh",
         [str(ident_ok), "--package-check-dir", str(pc)], 0)
    art.write_text("Testing package /somewhere/else_ynh\ninstall.basic: OK\n")
    os.utime(art, (time.time() + 1000, time.time() + 1000))
    case("foreign artifact fails", "completion_gate.sh",
         [str(ident_ok), "--package-check-dir", str(pc)], 1)
    r = subprocess.run(["bash", str(HERE / "completion_gate.sh"), str(disable)],
                       capture_output=True, text=True)
    if "CHECK" not in r.stdout or r.returncode != 0:
        failures.append("FAIL tests.toml disabling not advisory-flagged:\n" + r.stdout)
    case("--require-artifact with no harness dir fails", "completion_gate.sh",
         [str(clean), "--require-artifact"], 1)


def main():
    example_ynh = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        comment_polarities(td)
        upstream_key_polarities(td)
        completion_gate_polarities(td)
        if example_ynh:
            conformance_polarities(td, example_ynh)
        else:
            print("SKIP verify_conformance polarities (no example_ynh dir given)")
    if failures:
        print("\n".join(failures))
        print(f"POLARITY: {len(failures)} case(s) broken")
        return 1
    print("POLARITY: all cases discriminate correctly")
    return 0


if __name__ == "__main__":
    sys.exit(main())
