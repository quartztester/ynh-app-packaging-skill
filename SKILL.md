---
name: ynh-app-packaging
description: "Package, repair or audit a YunoHost 12 app package (_ynh): manifest, install/upgrade/backup/restore/change_url scripts, SSO, mail, config panels, catalog submission. Bootstrap every package from a FRESH clone of YunoHost/example_ynh, verify with the official CI, fix whatever fails. Use for any task touching a YunoHost app package. Native packaging only — no Docker/Kubernetes/LXC/VM as the app's runtime mechanism; helpers 2.1."
license: AGPL-3.0
compatibility: "Any agentskills.io-compatible agent. Needs a reachable YunoHost 12.x box (local or ssh), git, python3, and network access to github.com."
metadata:
  version: 3.32.10
  author: Hermes Agent
  tags: yunohost, packaging, debian, sysadmin
---

# YunoHost app packaging (YNH 12, helpers 2.1)

The workflow below is the skill. Everything else is lookup: open a reference only when the task reaches it. Write terse, lean packages — verbosity is the first thing reviewers reject.

## Environment conventions (defaults are this repo's maintainer; override yours)
| var | meaning | default |
|---|---|---|
| `GH_ACCOUNT` | GitHub account owning `<app>_ynh` repos | `quartztester` |
| `GH_TOKEN_FILE` | classic PAT file, mode 600, wired into git credential.helper and exported as `GH_TOKEN` for `gh` | `/root/.gh_token` |
| `WORKSPACE` | where packages are bootstrapped | `/root/workspace` |
| `COMMIT_AUTHOR` | noreply commit identity | `91350035+quartztester@users.noreply.github.com` |

## Workflow — in order
### 0. Environment guard, before anything
Sync THIS skill's own checkout first: the local dir is a clone of the maintainer's skill repo and the user expects the latest published version — `git -C <skill dir> fetch && git status -sb`; when behind, update (see Maintaining this skill for divergence handling; parallel sessions may have uncommitted or unpushed lessons — commit them, never drop them). Then `yunohost --version` major 12 **and** `/usr/share/yunohost/helpers.v2.1.d/` exists. On mismatch stop: every trap in this skill is validated against that core only.

### 1. Bootstrap from a FRESH example_ynh — every time, no exceptions
example_ynh is live upstream, not a snapshot to hoard. Clone it at the start of every packaging task:

```bash
git clone --depth 1 https://github.com/YunoHost/example_ynh "$WORKSPACE/.example_ynh"
mkdir -p "$WORKSPACE/<app>_ynh"
rsync -a --exclude .git "$WORKSPACE/.example_ynh/" "$WORKSPACE/<app>_ynh/"
git -C "$WORKSPACE/<app>_ynh" init -q    # the package gets its own history
```

Never hand-write `manifest.toml` or `scripts/` from memory, never copy an older package's layout. Joining an existing half-done package? Clone the same way and diff: adopt every template file it lacks (`doc/`, `.github/`, `tests.toml`, dotfiles).

### 2. Package
Edit the clone in place. Keep example_ynh's file set, names and v2 idioms (`ynh_config_add*`, `ynh_app_config_apply`, `ynh_systemctl`, `ynh_setup_source`). Every `ynh_*` call must exist in the local `helpers.v2.1.d` — hallucinated helpers are a hard linter failure. The same discipline applies to UPSTREAM config keys: grep the app's config source struct at the pinned release tag before wiring a key — no linter catches a made-up key an upstream writer accepts silently (see app-recipes.md §IPFS Kubo). `scripts/verify_conformance.py` checks this plus the file set.
Conformity is for the person who inherits the package next: they must understand it from one reading using only knowledge shared across packages — pick the mechanism that behaves identically in every package, never the clever generic one (https://forum.yunohost.org/t/11188; the doctrine the example exists to enforce).

### 3. Verify locally
Run [package_check](https://github.com/YunoHost/package_check), the same harness the official CI uses, before spending CI cycles. Keep that clone current — `git -C package_check pull --ff-only`, or clone it if absent, immediately before every run:
`YNHDEV_BACKEND=incus ./package_check.sh <repo-dir>` (in that clone; `-D` dry-run first to compare the matrix with `tests.toml`). Green means the completed run's per-test summary. Full setup and traps: references/workflow.md §Local package_check.

### 4. Run the official CI
Push a branch, open the PR against `testing` (every PR targets `testing`; a package repo keeps exactly two branches, `main` and `testing` — `main` is always the trunk, `master` never), comment `!testme` as its own comment, then read the bot's per-test summary once the badges settle. Dev CI only fires on YunoHost-Apps org repos; pre-transfer, local package_check is the same matrix. Mechanics: references/workflow.md §Official CI.

### 5. Fix, repeat, then report
One failing test at a time: read the per-test log, fix the cause in the repo (never on the box), re-run step 3, re-push the branch, re-trigger `!testme`. Stop when the whole matrix is green. A run killed by timeout or still in progress has no verdict — never call it green. Every fix must make the app actually work, not merely satisfy the harness's proxies (stderr counts, curl codes, log patterns) — allowed vs forbidden fix classes and the audit trail the user can verify: references/anti-cheat.md. Report: what passed, what CI could not cover, what is gated on user approval.

### 6. Ship it to the catalog
Green local matrix is the halfway point. Public repo → human verify → transfer to `YunoHost-Apps`
→ then ONE batch, no waiting between them: `!testme` in the org repo + catalog PR to
`YunoHost/apps` (linking the `!testme` PR, CI marked in-flight) + forum announcement. The only
remaining wait is a catalog maintainer merging the entry (user ruling 2026-12; replaces the old
wait-for-green chain — references/publish-and-catalog.md §4-6). Catalog-gated level holes and
`not in catalog` warnings before that merge are EXPECTED and count as green — judge only by the
results JSON's per-test `main_result` (publish-and-catalog.md §4).
No beta banner anywhere, personal or org (user ruling 2026-12: the WORKING BETA About-prefix
convention was tried and removed — pure complication; verification is the step-2 human gate and
CI, not a label). Repo description is just `<Name> package for YunoHost`.
Pushing the working draft as a public personal repo is pre-approved. Human verify (the user has
installed and actually used the app on their own box) and the org transfer each require explicit
user approval; the transfer approval covers the whole post-transfer batch — do NOT stop again to
ask before the catalog PR or the forum post, and do NOT wait for the `!testme` verdict. Anyone
else using this skill: the batch runs only for the package's owner after THEIR tested transfer
approval — never for a third party's package (references/publish-and-catalog.md §1–2, §5).
Org CI acceptance is the per-test table, not the badge: pre-registration yunorunner badges every run
`failure` (level>4 rule + the not-in-catalog critical), so a pass is the completed per-test summary
all-OK on both bookworm and trixie with only the catalog trio in the linter output
(references/publish-and-catalog.md §4, workflow.md §Verdicts). PR template, catalog-entry rules
(category by CORE function + live categories.toml/antifeatures.toml walk — never a snapshot or a
single topic-anchor), transfer gate, credential
prompts: references/publish-and-catalog.md.

## Rules that break a package if ignored
1. **Native only.** No Docker, Kubernetes, Podman, LXC/Incus or VM as the app's install/runtime mechanism — systemd unit, dedicated user, `ynh_setup_source`, native deps. Container-only upstreams are a packaging constraint, not an exemption: references/native-runtime-and-sidecars.md. (The CI harness itself may use containers.) Deviate only if the user acknowledges it in the current task.
2. **`helpers_version = "2.1"`** in `[integration]`. Without it a packaging_format=2 app silently loads the dead 2.0 helpers.
3. **example_ynh is the architecture.** Same file set, same idioms, no speculative settings, shared logic in `_common.sh`, no comment walls. Catalog level ≤4 hides the app and freezes upgrades for every installed instance; reviews reject deviating AI-generated packages.
4. **SSO by default** for any app with its own login — research its auth backends first (LDAP/OIDC/SAML/trusted-header/local): references/auth-backend-integration.md, wiring in references/ssowat-integration.md. `auth_header` DEFAULTS to true per permission: set it explicitly false on permissions covering Bearer-token API routes, or you ship an infinite login loop.
5. **No live-only fixes.** `ynh_setup_source` re-extracts on every pass and managed config is overwritten every time, so a box-side edit is unprovisioned until it is in the repo AND landed with `yunohost app upgrade <app> -u <clone>`. Durability doctrine: references/traps-lifecycle.md.
6. **Secrets live in app settings**, scripts re-render config from settings. Never regenerate on upgrade/restore: `ynh_app_setting_set_default --key=k --value=$(ynh_string_random)`.
7. **Comments: hard cap one line, or none — measured against the template, not absolute.** User standing rule: every script comment is a single line; multi-line why-blocks get trimmed on request even when they fit the budget. `scripts/comment_cleanup.py --baseline <example_ynh-clone> <repo>` blocks only on comments the package itself added (fleet ground truth: 64% of level-8 packages and example_ynh itself fail an absolute 15% budget — banners and template prose are house style). No wrapped-prose wall anywhere. A why that needs more than one line belongs in `doc/`, not in the script.
8. **Nothing leaks.** No names, emails, domains, usernames, IPs or box inventories in files, images or history — 3-layer audit before every push: references/repo-hygiene.md.
9. **Publish as `$GH_ACCOUNT`:** PAT from `$GH_TOKEN_FILE` (never in a remote URL), author `$COMMIT_AUTHOR`, repo `<upstream-name>_ynh`, tag `v<version>-ynh<N>` verified on the remote, sources as release assets. Stage **explicit paths** — a blanket `git add -A` in a package dir commits package_linter's `.manifest.v2.schema.json`, `.tests.v1.schema.json`, `.config_panel.v1.schema.json` and `.spdx_licenses`, which is why all four are gitignored (references/repo-hygiene.md). Changes to an already published repo: verify on the box, commit, then wait for explicit user approval before pushing.
10. **Ship the catalog set:** real `doc/screenshots/*.png` embedded in README.md (README_*.md extras are legacy — French lives in `description.fr`/`doc/*_fr.md`), square RGBA logo ≥180px with transparent corners, DESCRIPTION/ADMIN (+fr), canonical AGPL-3.0 LICENSE text, modes 755 for lifecycle scripts and 644 for `_common.sh`/`change_url`/`config`. Sourcing ladder (no upstream logo → author an original flat SVG glyph, no `<text>`, `rsvg-convert -w 512 -h 512` it; the SVG is scratch — ship the PNG alone) and presentation rules: references/repo-hygiene.md. Then write `doc/DESIGN.md` — only AFTER package_check is green AND the comment/cleanup pass (rule 7) is done, so it documents the final code and its citations stay true; maintainer map, fixed slot order for cross-package comparison: references/design.md. `doc/DESIGN.md` SHIPS: it stays in the repo through org transfer and catalog (maintainer standing preference, 2026-12) — keep it PII-clean like any shipped file (rule 8) and citation-fresh at every fix; completion_gate.sh MUST-fails on a missing, slot-incomplete or broken-citation DESIGN.md. The package's own `logos/` dir is only a pre-catalog carrier: delete it from every branch once the catalog PR is open (references/publish-and-catalog.md §5).
11. **Mail goes through the box's Postfix** when the app sends email: `127.0.0.1:25`, plaintext, no auth, never an external provider; From must be a domain the relay accepts (`app@<install-domain>` by default). Before deriving that From from `$domain`, check how the APP validates it: TLD-aware email validators (Joi `.email()`, isemail/isFQDN) match the TLD against the IANA list and reject CI's `app@sub.domain.tld`, killing the app at boot — when validation is strict, default the mail env pair (HOST + From) empty/optional and let the admin fill it per ADMIN.md. Prove it with a real send and a `status=sent` in mail.log: references/postfix-integration.md §Outbound.
12. **Level 8 is sustained freshness, not day-one green.** The catalog bar is ≥level 5 for ~a year, bot-computed. So: every pinned source declares an `autoupdate.strategy` (stable tags/releases only; per-arch `asset` regex when assets differ — 90% of level-8 packages do), and `tests.toml` registers the previous `~ynh` tag's commit under `test_upgrade_from` (54% of level-8 packages, median 1 entry). Without both, the package decays out of level 8 within a year no matter how green its CI was. The autoupdate PR generator is `apps_tools/autoupdate_app_sources.py`: it silently skips any app whose catalog state isn't `working` or whose `[resources.sources.*]` lacks an `autoupdate` table — no error, no PR. Fleet re-scans must enumerate maintainer-owned repos from the catalog (`YunoHost/apps` apps.toml `maintainers`), not from the personal account: after org transfer the `quartztester/<repo>` clone 404s and the package becomes audit-invisible (opengym missed autoupdate exactly this way).

## Checks CI cannot make (do these on a live box)
| check | pass condition |
|---|---|
| browser functionality | real portal login, primary write path exercised, result survives reload, no login bounce over ~15 s, nginx really serves the built output |
| endpoint matrix | from `/etc/ssowat/conf.json`: every `visitors` URI answers anonymously without a 302, every protected URI does 302/401 |
| config panel round-trip | get → set → get, asserted on the rendered file, not on the CLI exit code |
| backup → remove → restore | canary row + panel change created right before the backup is still there after restore, then the functionality gate again |
| change_url move | relocate once, re-run endpoint matrix + functionality gate, read a pre-move canary |
| mail send | app-level send returns 2xx and mail.log shows relay handoff |

Mechanics for each: references/workflow.md §Manual checks. CI already covers install variants, backup/restore, upgrade, change_url and the linter — don't re-run those by hand unless you are diagnosing a red scenario.

## What survives what
`ynh_setup_source` re-extracts every pass; managed config is rewritten every pass; panel applies re-render from the archived tree; `settings.yml` survives upgrades and is wiped on remove; app data belongs in `$data_dir`, `--keep` is the only sanctioned mutable set inside `$install_dir`.
**Blast-radius gate:** any maintenance change (fix/upgrade/enhancement) that deletes or replaces more than the bug requires — `full_replace`, `rm -rf` of a subtree, wipe-and-redeploy — requires the data-location audit, scope-shrink, and canary-upgrade gate in references/blast-radius-assessment.md BEFORE proposing. We never override or lose user data to ship a fix; CI provably cannot catch collateral data loss. Fix routing: app-code fix → `patches/<source_id>/` (helpers 2.1 `ynh_setup_source` auto-applies `patches/<source_id>/*.patch` with `patch --strip=1` — never hand-write the apply step in install/upgrade; "no script applies the patch" is platform behavior, not a bug), real divergence → fork and pin in `[resources.sources]`, config → `conf/` template. Full doctrine: references/traps-lifecycle.md.

## Repair map — load the file matching the symptom
| symptom | reference |
|---|---|
| helper name unknown, `__FOO__` templating, env quoting, config_panel.toml, systemd helper signatures, restore permissions | references/traps-helpers-and-panels.md |
| what survives upgrade, backup/restore mechanics, canary, half-registered apps, remove cleanliness | references/traps-lifecycle.md |
| fix/upgrade/enhancement touches install_dir or deletes-replaces anything; is full_replace safe here | references/blast-radius-assessment.md |
| npm/bundler/python build failures, engine pins, SPA auth, demo modes, throttles, Laravel, root helpers, deb wrapping | references/traps-build-and-appcode.md |
| driving yunohost ops (locks, PTY prompts, background jobs, op-log forensics), portal test hygiene | references/traps-box-and-ops.md |
| 401s despite valid creds, injected/rewritten Authorization headers, permissions that don't gate, public URIs 302ing, regex URIs | references/ssowat-integration.md |
| how should this app authenticate at all | references/auth-backend-integration.md |
| mail hooks, outbound SMTP, pipe/VERP | references/postfix-integration.md |
| container-only upstream, private sidecars, pinned runtimes, privileged/kernel-device apps | references/native-runtime-and-sidecars.md |
| what admins do to installed apps (backups, moves, SFTP, relays, certs, migrations) | references/admin-ops-interface.md |
| installed app broke right after a version-bump upgrade; upstream private or docker-only | references/upgrade-regression-forensics.md |
| service restart-loops and `wait_until` timeout only in CI, works on a real-domain box | references/workflow.md §Diagnosing a red install (CI-only boot death) |
| start gate times out in CI but passes locally; `--full_replace` clobbers config; restore dies on half-extracted build output | references/traps-start-gate-and-backup.md |
| "is this random `_ynh` package working?" / duplicate packages for one upstream | references/upstream-repo-staleness-triage.md §Viability verdict / §Duplicate scan |
| where implementation truth lives (core code, org repos, helpers) | references/core-internals-map.md |

## References — read on demand, not up front
- references/workflow.md — the lifecycle mechanics behind steps 1–5: bootstrap, every local check, package_check setup, official CI, verdict rules, multi-instance decision, reviewer/comment bar, feasibility probe, repo audit.
- references/official-docs.md — index of every official dev-doc page plus documented-but-easily-missed facts (manifest keys, resources, helpers surface, hooks, dev environments, quality levels, doc-vs-box contradictions).
- references/repo-hygiene.md — PII audit, logo/screenshot sourcing, portal tile, conformance sweeps, `tests.toml`, branch discipline, catalog submission and its PR.
- references/ui-questions-panels-docs.md — install questions, config panels, ADMIN.md wording, and the standard for an admin GUI the package ships itself.
- references/upstream-repo-staleness-triage.md — one lagging `_ynh` repo or the whole fleet: why it lags, is the update bot dead; viability verdict of any third-party package (host-side build+boot, no install); org-wide duplicate/overlap scan.
- references/publish-and-catalog.md — the production path after green CI: public repo, human verification, org transfer (and what to do without membership), the two-job org-CI acceptance rule, the catalog PR template, forum + fediverse announcement, credential prompts.
- references/app-recipes.md — verified builds and their quirks, one block per app class.
- references/data-engine-recipes.md — engine-class builds (BEAM, ClickHouse, OpenSearch/JVM): kernel settings, lifecycle, hot-backup rules.
- references/blast-radius-assessment.md — long-term maintenance doctrine: never lose user data to a fix. Data-location audit, scope-shrink, state redirection, canary upgrade, PR acceptance for any change that deletes/replaces beyond the bug.
- references/eval-suite.md — pinned eval set + rerun protocol; `scripts/eval_score.py` scores one run against the rubric.
- `scripts/` — `verify_conformance.py` (MUST: file set + hallucinated helpers + pins; STYLE: template cosmetics, advisory; `--upstream-src DIR` = advisory CHECK of conf/ keys against upstream source at the pinned tag, `--strict-upstream` promotes to MUST), `comment_cleanup.py` (comment budget; `--baseline` = delta vs example_ynh), `comment_gate.py` (proves a cleanup touched only comments), `pii_gate.sh` (pre-push PII sweep), `completion_gate.sh` (MUST: exit-0 definition of done + green-claim gate — forbidden fix patterns, stale-green vs newest package_check artifact, run last and paste output), `verify_skill_integrity.py` (this skill's own reference/link check; also fails scripts named in docs but absent on disk), `test_gates.py` (gate polarity self-check; run before every push).

## Maintaining this skill
- Commit every edit: `scripts/verify_skill_integrity.py .` must pass (references resolve both ways, per-file line budget), `scripts/pii_gate.sh` before pushing, then bump `metadata.version`, append the `## <version>` entry at the BOTTOM of `CHANGELOG.md`, tag `v<x.y.z>`, `gh release create <tag>`.
- Pick the version bump only AFTER `git fetch && git tag -l 'v*'` + reading origin's CHANGELOG tail: parallel sessions ship lesson releases while you edit, and a tag number you already committed locally may exist upstream with different content. On collision: commit your edits, `git reset --hard origin/main`, re-apply them over the fresh base (skill_manage patches replay cleanly when upstream touched disjoint sections), renumber to the next free semver, re-run gates, tag that. Never reuse or re-point an existing tag.
- Diverged skill dir (ahead N / behind M) where neither side rewrote history (`git merge-base --is-ancestor` holds on both sides): plain `git rebase origin/main` after committing local edits — it lands clean when local and upstream commits touch disjoint files, and that is the common case for concurrent-session lesson commits.
- Re-syncing a diverged local skill dir after upstream rewrote its history: a merge produces add/add conflicts everywhere — do not merge. Commit local edits first, prove per-lesson uniqueness by grepping upstream's clone for each local lesson's distinctive phrase (history being 'not an ancestor' does NOT mean the content is missing — rewritten history often carries reworded equivalents), then `git branch legacy-local HEAD` as the safety net, `git reset --hard origin/main`, and transplant only the lessons with zero upstream hits into their canonical files before the normal gates.
- Backfilling older tags/releases: GitHub's Latest badge follows creation time, not semver — after cutting a late older release, re-assert it: `gh release edit <newest> --latest`.
- One canonical home per trap: fold a lesson into the existing file and delete the duplicate instead of adding a parallel section. A rule earns a place only if a real live failure proved it or it covers a script every package ships.
- Decay triggers — the skill is pinned to YNH 12 + helpers 2.1 and WILL rot; re-audit (`official-docs.md` procedure + rerun the eval set) on any of: a YunoHost core release (helpers move with it), example_ynh bumping `helpers_version`, a package_check release, the Debian 13/trixie base transition, or packaging v3 leaving experimentation (forum.yunohost.org/t/30114). `.github/workflows/skill-gates.yml` catches template drift automatically on every push.
- `pii_gate.sh` pattern file: one regex per line, NO inline `(?i)` flags — patterns are OR-joined and Python ≥3.11 rejects a mid-pattern global flag ('global flags not at the start of the expression'); spell the case class out (`[Ee]rik`) instead.
- Human docs live in `CONTRIBUTION.md` / `CONTRIBUTION_fr.md`. They are not part of the agent's load path — don't read them to package an app.

## AI-use policy — verbatim from the official packaging docs
> If you still decide to use AI, we highly recommend you to be transparent and responsible about it, and "own" it: you must be able to understand and explain every piece of your code as if you wrote it yourself, you must be able to explain what it does and why you chose to implement it this way. You can't just throw something you don't even understand yourself at other people, and expect them to maintain it for you.
>
> — https://doc.yunohost.org/en/dev/packaging/

In practice: you own every line this skill helps you produce, including the ones you wrote. Nothing is done until it survives real install / upgrade / backup / restore / CI cycles.

Two distinct AI classes, do not conflate: AI-BASED apps (LLM frontends, chatbots) face policy rejection on the app itself (`YunoHost packagers do not wish to promote AI, and training AIs is not lean` — rejectedlist fastchat); AI-GENERATED packages face reviewer-slop rejection and can be rejected without review (`!reject AI-generated, little reputation` — https://github.com/YunoHost/apps/pull/3709; `whatthefuck.gif, also AI` — pdftochat). The second is the one this skill fights: ship zero LLM tells — linear lifecycle scripts, no comment prose walls, why-only comments, and the disclosure trailer the user prefers.
