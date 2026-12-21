
## 3.15.0 (Radarr transfer-run corrections)
- .NET: inspect tarball layout first (v7+ = apphost+dll dir, not single-file; EXTRACT_BASE_DIR dead there); updater pin = package_info UpdateMethod=external, only read when payload lives in $install_dir/bin; wait_until --timeout=180 for first-boot migrations.
- Traps: redaction truncates plain sha256 hex too (verified:true lies; verify digests by length/equality); `app change-url` hyphen; no `-F` on backup create/change-url.
- Eval: Radarr suite 7/7 one-shot — *arr class transfer proven.

## 3.16.0 (Gitea L8 run)
- workflow: suite reinstalls over KEPT data_dir — CLI provisioning must be idempotent, never purge mid-probe; CLI is `app change-url` (hyphen).
- ssowat: basic-auth strip → protect_against_basic_auth_spoofing=false + permission rebuild.
- appcode: 644 bare binaries after setup_source; prove mount mode (root vs basepath) before choosing proxy_pass form; base64url secrets; read app CLI --help defaults.

## 3.17.0 (Miniflux run, L6 green one-shot)
- Manifest: pattern FORBIDDEN on password questions (schema+linter lie, core crashes); [resources.database] type=postgresql naming; apt-before-database order.
- Go class: binary's own migrate subcommand as env smoke test; verify API endpoints at pinned tag (upstream docs drift).
- ssowat/workflow: core auto-migrates plain permission URIs at change-url — manual re-pins duplicate; verify via conf.json instead.

## 3.17.0–3.18.0 (Miniflux L8 + Vaultwarden Rust class)
- Miniflux: password-question pattern ban, resources naming/order, Go env smoke test, change-url URI auto-migration.
- Vaultwarden: cargo OOM vs cgroup+co-tenants (j1+cg64, 2.4GB measured), cache-warm tuning (no Cargo.toml patches), sparse index, unwritable-LOG_FILE silent hang, config_add needs mkdir, tests.toml only-on-default raises.

## 3.19.0 (Discourse fix-run)
- Env files must not contain PATH= (clobbers run_in_app PATH at next source); no invented helpers — grep helpers.d.

## 3.20.0 (Jenkins probe run, rules drafted in-checkout by packaging child, curator-landed)
- Ports: bare non-port key under [resources.ports] = port name, bool crashes compute_todos; exposed defaults false.
- NEVER rehearse `yunohost app upgrade` without -u: silently fetches OFFICIAL catalog package.
- ynh_systemctl --wait_until journal branch: journalctl|grep --quiet SIGPIPE (141) under pipefail = never matches; ship real log file via StandardOutput=append:.

## 3.21.0 (Discourse finisher)
- is-active + NRestarts sweep after install (suite green hides crash-looping sidekiq); in-container secret generation (host redactor corrupts pushed scripts).

## 3.22.0 (Jenkins close-out)
- Public-install validation contract: anonymous GET must return 200 (own-auth apps 403-cascade all tests).
- In-daemon first-boot hooks fail silently; assert marker line after wait_until.
- SystemCallFilter deny-list baseline kills JVMs; per-line empirical carve-outs.

## 3.23.0 (eval bar raise)
- Definition of done = perfect L7: full matrix, zero linter errors/warnings/improvements; tests.toml disabling = eval fraud.

## 3.23.1 (Prowlarr perfect-7)
- Verified .NET seccomp form (deny-only + EPERM, no allow-list); JVM counter-case pinned per-runtime.

## 3.24.0 (Prowlarr+Radarr perfect-8 close)
- Corrected seccomp rule: @all invalid on systemd 252 (empty allowlist = SIGSYS everything); @clock never deniable; verified deny form.
- Stale-lint L5 trap (lint at start vs completion commit); generator-README gates L7; improvements = errors.

## 3.24.1 (jenkins close)
- @privileged (not @clock) kills JVM deny-lists; @clock+EPERM boot-clean verified.
- Probe-drift, pgrep-self-match, verdict-string display quirks documented.

## 3.24.2 (transmission close-out)
- proxy_redirect for path-prefix daemons; app-owned-state panel procedure; template-token env facts.
- incus push -r no-op, redactor $() corruption, build-heavy suite time inflation.

## 3.24.3 (local-session re-merge)
- Re-adopt upstream 3.24.2 after diverged local fork; transplant local-only lessons: IPFS Kubo recipe + upstream config-key grep rule (SKILL.md §2), Xvfb SIGSYS case folded into the deny-list trap bullet.

## 3.24.4
- Blast-radius gate in §What survives what: upgrade changes that delete/replace beyond the bug (full_replace, rm -rf install subtrees) need a data-location audit (systemd env, template render targets, live-box find) before proposing; CI+lint provably cannot catch collateral data loss (trilium_ynh PR#136 review).

## 3.25.0
- Gate moved into dedicated references/blast-radius-assessment.md (maintenance doctrine, not initial packaging): invariant "never override or lose user data", why CI structurally cannot catch data-wiping upgrades, 5-step gate (enumerate state → prove live → shrink scope → redirect/--keep → canary upgrade), PR acceptance rules, known state-in-install_dir offenders (trilium, uptime-kuma). SKILL.md keeps the pointer, repair-map row added; traps-lifecycle canary/full_replace bullets folded in.

## 3.25.1
- Blast-radius ablation eval iteration 1 run (40 open issues / 40 apps, A/B doctrine ablation): gate caught 5 latent data-loss paths the no-doctrine arm left unfixed, introduced 0 nukes (3 harmless over-corrections, 1 anti-pattern -> new acceptance rule: no ynh_die canary inside lifecycle scripts). Harness vendored to scripts/blast_radius_eval/ (EVAL_DIR env), record in ITERATION-1.md; eval-suite gains ablation-class protocol + rerun hook. Structural gap logged: choice-of-mechanism (trilium-shaped) scenarios = iteration 2.

## 3.25.2
- Blast-radius iteration 2: 40 issues steered at the full_replace failure mode (26/40 repos already on full_replace) + 2 pinned trilium-shaped scenarios. Baseline voluntarily shipped 4/40 unprotected wipes (incl. the trilium mistake verbatim, self-confessed "any state living there dies in wipe. Unverified assumption"); doctrine arm 0 nukes, 0 refusals, 13 extra latent paths caught; iteration-1 rules propagated on their own (ynh_die deleted from a baseline patch citing the acceptance line).
- Doctrine +6 general lines from measured failures: protection-is-a-mapping acceptance rule; kept-yet-re-rendered contradiction detector; keep-list parse verification (comma-vs-space split); relocate-state-out when upstream refuses mixed old/new layouts; irreversible migrations and admin-managed non-file state (ACLs, shared authorized_keys) added to trigger classes; patch-ADDED mechanisms audited exactly as hard as pre-existing ones.
- Harness iteration-2 files vendored (harvest2/build_chunks2/grade2/ITERATION-2.md). Grader lesson: keyword graders share the blind spot — adjudicate delete/overwrite mechanisms by hand.


## 3.25.3
- Four preventive doctrine lines from iteration-2 failure shapes (no eval rerun needed: additive guardrails, no mechanism-shape change): symlink delete-through guard (trailing-slash rm deletes THROUGH a symlinked state dir); destructive-ops-last ordering (nuke-then-fail leaves new files over old state, YunoHost does not auto-restore); backup/restore parity (state protected only when covered in upgrade keep AND backup scope AND restore re-creation with ownership before first start); refuse downgrade on forward-only schemas.

## 3.25.4
- Scribe close (7 commits batched): Crystal shard.lock git-URL + PATH-quoting build traps; config-token hard-fail vs silent-empty locals; tool-redaction corrupts secret-looking template bytes (od-verify after write); package_check exit 0 despite all-FAIL, full host dep set (pycurl/bs4+lxml/toml); catalog-only linter criticals are expected pre-registration; manifest version = upstream declared version only, sr.ht autoupdate strategies exist; post-compaction ruleset reload gate before any done-claim.

## 3.25.5
- workflow.md: blind-subagent delegation list (ruleset audit, anti-cheat, blast-radius, blind evals, live gate + logo vision) with the child contract and the do-not-delegate set.

## 3.25.6
- scripts/completion_gate.sh: scripted exit-0 definition of done for a package (conformance, comments, manifest rules, catalog file set, logo geometry, exclusion gate, linter, PII, pushed/tag/About remote readback). Negative-tested: missing DESIGN/logo/autoupdate all flip it to FAIL + exit 1.

## 3.25.7
- traps-box-and-ops: YNH 12 backup paths/list-shape/restore-argument/settings-in-archive, plus the empty-string equality canary trap.

## 3.25.9
- traps-build-and-appcode: package_check host-disk floor + ENOSPC fake failures, SUCCESS/FAIL markers over blank level-table, verify_conformance cache-file cleanliness trap.

## 3.25.8
- traps-build-and-appcode: generated diffs must carry the `\ No newline at end of file` marker; audit upstream python pins against the CI matrix (py3.13 `cgi` removal); origin-hardcoded SPA → full-domain-only packaging; no-tag/no-version repos are the sole date-version exception.
- workflow: package_check's global pcheck lock — chain behind an active run, never delete the lock.

## 3.24.3 (transmission close)
- Level-render vs linter-JSON divergence both directions; eval_score.py scenarios_from_log cannot parse real package_check summary (manual mapping needed — script defect).

## 3.24.4 (discourse close)
- test_upgrade_from-from-own-branch trick for true cross-version upgrades; tests.v1 url-key ⓘ trap; snapshot-freeze hazard.

## 3.24.5 (cryptpad close)
- Legit full-domain subdir exclusion pattern (evidence format); node nginx cache-header conflicts; hide_warnings subshell; LICENSE placeholder trap.

## 3.26.0
- completion_gate.sh restored + green-claim gate: the 3.25.6 entry recorded a file that was never committed (SKILL.md's scripts/ line pointed at it for two releases — dangling-gate class). Now scripted from anti-cheat.md's audit-trail: forbidden fix patterns (|| true, set +e, expect_return_code, harness/environment sniffing), stale-green check (every manifest/tests/scripts/conf file must be older than the newest verdict.json/results_N.json/full_log_N.log), tests.toml disabling keys advisory, --require-artifact flips artifact-absence to MUST for final pre-report runs.
- verify_conformance.py --upstream-src DIR [--strict-upstream]: conf/ toml/ini/json/yaml template keys matched against upstream source tokens at the pinned tag (exact + embedded-identifier tiers); closes the invented-key gap step 2 warns about. Advisory CHECK by default — format quirks would false-positive.
- Same check validated against official linkstack_ynh + LinkStack v4.8.8: two real bugs fixed — env templates were skipped entirely (Laravel's contract IS the upstream .env.example; now matched contract-first then code tokens), and tier-2 per-part substring matching flagged almost nothing (part 'key' embeds in appkey/apikey/...; now whole-key join only). 41/41 real linkstack env keys silent, planted key flagged.
- test_gates.py: polarity fixtures for both (planted zzqq key, planted || true, exclude key, --require-artifact); case() now dispatches .sh via bash.
- traps-lifecycle: headless-app-gaining-web-UI upgrade transition is core-blocked (main-permission URL provisioned before scripts/upgrade sees old settings) — omit the upgrade-from or file a core issue, never hack the manifest.
- workflow: pgrep-chained package_check waits self-deadlock (waiter cmdline matches its own pattern) — watch the harness's pcheck-*.lock instead; sed -i -n truncation trap; fleet-audit child loop contract (AUDIT_RULES.md once, per-child JSON schema, ls-remote readback); prune the WORKTREE before package_check (it tests the directory, not HEAD).

## 3.26.1 (gitea validation close)
- completion_gate.sh: expect_return_code MUST→advisory — official gitea_ynh asserts 401 on api + container-registry endpoints, normal hygiene; invented-vs-proven is judgment and a grep that fakes it trains agents to route around the gate. MUST kept for || true, set +e, harness sniffing.
- verify_skill_integrity.py: scripts/ named in docs but absent on disk now fail (the 3.25.6 dangling-gate class); package-relative paths (_common.sh, sources.sh) allowlisted; test_gates.py registered in SKILL.md scripts list.
- verify_conformance.py: non-bash files in scripts/ (.sql data files) no longer bash/shebang-checked (gitea_ynh fix_user_db_for_local_users.sql false-MUST x2).

## 3.26.2 (anonymousoverflow 2026-12-10)
- traps-helpers-and-panels: `--wait_until` + file `--log_path` tails `--lines=0` after start — a service printing its startup line once (example unit's `StandardOutput=append:`) intermittently never matches and dies at the CI 120s timeout; journal branch re-reads `journalctl --since` and is race-free. Fix = journal capture + `--log_path=systemd` + drop logrotate/--log/var-log plumbing.

## 3.26.3 (anonymousoverflow live install 2026-12-10)
- traps-box-and-ops: `/yunohost/api/login` is NOT the portal login — 401 for LDAP-verified creds in every shape; scripted SSO gates must use `/yunohost/portalapi/login` (`{"credentials":"user:pw"}` → yunohost.portal JWT). Verified end-to-end against a live gated app.
- traps-box-and-ops: `yunohost user update` takes bare username, not email (`user info` accepts both); verify throwaway-user creds with `ldapwhoami` before blaming app auth.

## 3.26.4 (anonymousoverflow catalog submission 2026-12-18)
- publish-and-catalog §3 + rule 10: doc/DESIGN.md is a private pre-transfer authoring map — delete it from every branch of the org repo immediately after transfer, push, verify per-branch ls-tree, re-check open PRs still have a diff.

## 3.26.5 (anonymousoverflow catalog PR 2026-12-18)
- publish-and-catalog §5 + rule 10: after the catalog PR is OPEN, delete the package repo's logos/ dir from every branch (catalog logos/<id>.png is canonical; generated README points there). Merge, never force over yunohost-bot Auto-update READMEs commits.

## 3.26.6 (forum-post directive, user 2026-12-18)
- publish-and-catalog §6: forum title formula `[<App Name>] <2-5 word description>`; Tags `["Apps", "English"]`; body first paragraph follows the short-description style rules.
- repo-hygiene: Short-description style bullet (tile/forum/blurb): what the app is/does/allows; no free/libre/self-hosted noise, no "Web app to..." prefixes, no single-word+software/server/system shells, no tech-stack mentions, no fuzzy adjectives (lightweight/simple/best/easy).

## 3.26.7 (detailed-description directive, user 2026-12-18)
- repo-hygiene: Detailed-description style bullet (doc/DESCRIPTION.md): is/does/allows focus + real multi-line feature list; related-software pointers (clients/companion apps) encouraged; tech under the hood secondary; strip self-hosted/libre claims incl. upstream copy-pasta "self-hostable"; no leading-space list items (code-block render); headings level 3+ (### Features); description.fr REQUIRES DESCRIPTION_fr.md.

## 3.26.8 (forum announcement 2026-12-20)
- publish-and-catalog §6: tags must pre-exist — forum.yunohost.org has english, NO apps tag (404), TL1 cannot create tags; post language tag only. GitHub-SSO-vault login flow proven end-to-end (fill + enter_code + CDP cookie export to ~/.forum_cookie for curl uploads/posts; localhost fetch from https page blocked by private-network policy — base64 via CDP exceeds chunk limit; use CDP cookies + curl instead).

## 3.26.9 (announcement misplacement 2026-12-20)
- §6 venue corrected: new-app announcements belong in Announcements/Apps (cat 23), not Contribute Room; staff moved our topic to discuss-apps as the wrong-board consequence.
- Category chip vs tag confusion documented; owner PUT category = silent no-op at TL1; moderator-flag UI flow (notify_moderators) is the escalation path; /post_flags.json + /flags/create 404 on 2026.11.

## 3.27.0 (maintainer policy flip 2026-12-20)
- doc/DESIGN.md is now KEPT in the org repo: rule 10 + publish-and-catalog §3 inverted from 'private pre-transfer map, delete at transfer' to 'ships permanently' (maintainer standing preference). PII rule 8 and citation freshness still apply to it like any shipped file; §5 logos-deletion untouched, back-reference rewritten.

## 3.28.0
- Autoupdate doctrine (opengym post-mortem): rule 12 documents the central generator
  (`apps_tools/autoupdate_app_sources.py`) silent-skip conditions; fleet scope must enumerate
  maintainer-owned catalog apps, not the personal account (org transfer makes `quartztester/<repo>`
  404 and audit-invisible). upstream-repo-staleness-triage.md gained the full eligibility/behavior
  section + viability-verdict and duplicate-scan procedures.
- WORKING BETA banner convention (user, 2026-12): personal repo README carries the banner line
  under the title (outside generator markers); deleted in a pre-transfer commit so org repo and
  catalog never show it. §1/§3 + workflow step 6.

## 3.28.1
- WORKING BETA carrier corrected (user, 2026-12): the banner lives in the GitHub About
  (description) as `WORKING BETA <Name> package for YunoHost`, NOT the README. Strip it with
  `gh repo edit --description` BEFORE transferring — after transfer the maintainer may hold only
  push on the org repo and metadata PATCH answers 404 (hastebin-ansi transfer proved this live).

## 3.28.2
- Reference line-budget repair (3.28.1 shipped one line over the 130 budget; gates now re-run green).

## 3.29.0
- WORKING BETA convention REMOVED entirely (user ruling 2026-12: complication, no value — the
  human verification gate and CI are the signal). Repos get the plain `<Name> package for YunoHost`
  description from the start; kept the hard-won fact that post-transfer metadata PATCH 404s unless
  the org grants admin, so descriptions must be final before transferring.

## 3.29.1
- Line-budget repair for 3.29.0 (gates re-run green before ship this time).

## 3.29.2
- Badge-poll pitfall: settle predicate must exclude running/scheduled/queued too (false-SETTLED seen live).

## 3.30.0
- completion_gate.sh MUST #3: `doc/DESIGN.md` present and template-complete (3 H2 sections + all 13 Decisions slots) — user ruling 2026-12-20: the maintainer map is part of done, not optional catalog garnish.
- Rule 10 logo line: explicit no-upstream-logo fallback (original flat SVG glyph → `rsvg-convert` 512px PNG), pointer only — ladder itself already in repo-hygiene.md.

## 3.30.1
- Rule 10 logo clause: SVG is scratch only — commit the rendered PNG alone (user ruling 2026-12-20).

## 3.30.2
- anti-cheat.md: title/return-code curls don't prove subdir frontend rewrites (sub_filter base-href, asset paths) — raw index.html passes while assets 404; require rendered screenshot or body-grep on the rewritten marker (found by blind anti-cheat audit on rss-proxy_ynh).

## 3.31.0
- Batch shipping per quartz ruling 2026-12: after the transfer approval, `!testme`, the catalog PR
  (linking the in-flight testme PR, "CI in progress" body line) and the forum announcement fire
  back to back — no CI wait; only the catalog merge is left to org maintainers. The transfer
  approval is the single owner approval; the batch never runs for a third party. (Rebased over the
  3.30.0-3.30.2 collisions from a parallel session.)

## 3.31.1
- Catalog-gated results are not failures (quartz ruling 2026-12): `not in catalog` card lines and
  level-table holes (L1/L5/L7, "Global level 0") are expected until the §5 PR merges — the green
  bar is per-test `main_result=success` in results_N.json (verify its `app` field: stale files from
  a previous package impersonate yours). Missing local trixie appci image = suite never ran, not a
  package failure; org CI trixie matrix covers it; never report an unexecuted suite as green.
  Also ships parallel-session lessons: bound-setting panel-domain trap + version-collision rule.

## 3.31.2
- Transfer gate detail: active org membership alone gets a 404 on transfer-ownership — the org must
  grant repo-creation/transfer permission (freetar 2026-12; precedent forum t/40876, staffer invite).
  Remedy: transfer-request topic in Contribute Room (category 20 requires a language tag or 422),
  watcher cron resumes the chain. (3.31.1 itself: catalog-gated results = expected; see CHANGELOG.)

## 3.32.0
- Catalog category/antifeature rules grounded on the live catalog (2026-12-21): category = CORE
  FUNCTION from live categories.toml corroborated by 2-3 nearest apps, never a single topic-sharing
  anchor (freetar matched funkwhale->multimedia on topic; role differs); alternative frontends are
  categorized by the DOMAIN they front (invidious/piped -> social_media/videos). Antifeatures: fetch
  antifeatures.toml LIVE at submission and walk ids against upstream behavior (63/737 apps declare
  one; empty is a claim). Corrected stale "catalog carries no subtags" — 481/737 entries use them.
  Also carries parallel-session uncommitted lessons (DESIGN.md citation gate, patches/<source_id>
  auto-apply note, draft-from-skeleton rule).

## 3.32.1
- Generalized the category rule per maintainer feedback: pick by the ROLE the user plays on their
  own instance ("on my instance I …" -> categories.toml descriptions), role-matched anchors not
  topic-keyword anchors, apps.yunohost.org browse-test as final check, multi-function apps take the
  primary role and carry the rest as subtags (nextcloud). Frontend/domain wording demoted to one
  worked example. PR YunoHost/apps#3777 updated with the rules' outcome (non-free-network
  antifeature commit + body citing funkwhale/navidrome).

## 3.32.2
- Catalog PR template: dropped the "I will maintain this repo to the best of my ability." line
  (owner ruling 2026-12-21 — no unverifiable promise; maintenance is proven by commits), added an
  optional Antifeatures justification line. PR#3777 re-applied: body without the promise, category
  moved multimedia -> reading (role = third-party content reader, anchors kiwix/ladder; music
  subtag dropped — not a valid reading subtag).

## 3.32.3
- Catalog PR template CI line simplified to `CI: <link>` (owner ruling 2026-12-21) — the bare link
  says it; no "CI in progress" prose. Re-applied to PR#3777.

## 3.32.4
- Catalog entry format: NEVER include `added_date` — the catalog bot stamps it at merge (exemplar
  PR#3689 diff carries none; owner ruling 2026-12-21). publish-and-catalog.md had contradicted
  repo-hygiene.md's correct OMIT rule; fixed. PR#3777 entry updated accordingly.

## 3.32.5
- Catalog PR body disclosure line: owner ruling 2026-12-21 replaces
  "Review by me and installed on my machine for testing. LLM assistance was used." with the exact
  line "LLM Disclosure - Used." (human-verify gate lives at publish-and-catalog §2, not in the PR
  prose). Re-applied to PR#3777.

## 3.32.6
- 3.32.5 reverted same day by owner: original line "Review by me and installed on my machine for
  testing. LLM assistance was used." restored in the template and PR#3777 — owner prefers it; it
  also states the human-verify fact reviewers care about, not just AI use.

## 3.32.7
- Doc renderer traps (opengym webadmin screenshot 2026-12-21): (1) every newline in doc/*.md is a
  hard break in the renderer — paragraphs must be ONE physical line, editorial 80-col wrapping
  renders as a ragged mid-sentence column; (2) hydration rule — docs must use `__SETTING__`
  placeholders for instance-specific values (port/domain/path), never `<port>`, defaults, or
  "run yunohost app setting" instructions, proven with a _hydrate_app_template sweep before
  shipping. Applied to opengym_ynh branch docs-one-line-paragraphs (5 doc files) and
  flaresolverr_ynh admin-show-port.

## 3.32.8
- Initial org CI run now targets `testing`, never `main`/`master` (org reviewer ruling on
  freetar_ynh#2: "you should always PR to testing then to main or master"). The empty-commit
  first-run PR bases on `testing`; a fresh transferred repo gets `testing` created with
  `git push origin origin/main:refs/heads/testing` instead of the old testing->main CI-vehicle PR.
  Fixed publish-and-catalog.md §4 (--base main), workflow.md §Official CI, SKILL.md step 4.

## 3.32.9
- Branch policy, owner ruling 2026-12-21: a package repo keeps EXACTLY two branches,
  `main` (always the trunk and default) and `testing`; `master` never. Transferred repos
  carrying a stale `master` default get restored to that shape: `testing` from the content
  branch, stale `master` fast-forwarded to `main` (push-only ok), default-flip + master
  deletion handed to the owner (needs admin; never contact staff). apps.toml `branch` is
  `"main"` + read-back proof. SKILL.md step 4, workflow.md §Official CI,
  publish-and-catalog.md §5, repo-hygiene.md branch pitfall.
- Carried in: orphaned references/traps-start-gate-and-backup.md (start-gate journald
  gate, --full_replace config collision, backup artifact exclusion, package_check CLI)
  now wired into the repair map; PR retarget REST-fallback bullet from the prior session.
## 3.32.10
- Local package_check must run BOTH distros (bookworm/stable + trixie/unstable — the
  installer hard-refuses YunoHost stable on trixie, so a trixie run pinned to stable dies
  before test 1 with a base-image error, not a package failure). Base-image trap corrected:
  when the registry lacks a distro-branch appci image, `--rebuild` builds it once; bases for
  different distro-branch pairs coexist on one box. broadcast-box_ynh packaging run 2026-12.
## 3.32.11
- `--rebuild` publishes the base image then EXITS without running the matrix; relaunch
  the same command without `--rebuild` immediately after. broadcast-box_ynh 2026-12.
