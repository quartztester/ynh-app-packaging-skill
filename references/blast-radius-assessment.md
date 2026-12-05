# Blast-radius assessment — long-term maintenance doctrine

Invariant: a fix, upgrade, or enhancement NEVER overrides or loses user data. Not on the first upgrade, not on the tenth, not "temporarily until CI is green". Mechanism breadth is a risk decision, and this file is the gate for it. Applies to every change to an ALREADY-installed app's lifecycle scripts (`upgrade`, `remove`, `change_url`, config migration) — the maintenance half of packaging, where real users' data is already on disk. Initial packaging has no data to lose; maintenance always does.

## Why CI cannot be the gate

- `test_upgrade_from` boots a FRESH instance: zero user data before the upgrade. A data-wiping upgrade script passes the entire matrix. Green CI proves "boots on an empty box", never "data survives".
- The linter validates syntax; `--full_replace=1` is legal syntax. No upstream check knows app X's state layout.
- Human maintainer review is the only upstream gate, and it is knowledge-luck: it catches the wipe only when a reviewer happens to know where the app stores its database (trilium_ynh PR#136: `full_replace` fix reviewed "this passes ci but wipes the data").

Therefore: the author performs the assessment before proposing, because nobody downstream can.

## The gate — run it before writing any change that deletes or replaces more than the bug requires

Trigger classes: `--full_replace`, `rm -rf`/`ynh_safe_rm` of an install or data subtree, wipe-and-redeploy, directory re-creation, config overwrite of an app-managed file, irreversible in-place mutation (`db:migrate`, app `--upgrade` steps — dump the DB first; a failed forward-only migration is data loss — and refuse downgrade explicitly, the old binary corrupts the new schema), and overwrite of admin-managed non-file state (permission/ACL choices, admin edits inside shared files like `authorized_keys` foreign keys — harden fresh installs instead of overriding existing admins). The gate audits the mechanisms your patch ADDS exactly as hard as the pre-existing ones it leaves alone.

1. **Enumerate mutable state.** Upstream docs for db/documents/home paths; every `Environment=` line, `ExecStart` and `WorkingDirectory` in `conf/systemd*`; where templates render inside `$install_dir` (ynh_config_add destinations, symlinks); what the app writes at runtime (grep upstream source for write paths / data-dir env); the backup/restore scripts' own path list. Contradiction detector: any path appearing in BOTH the `--keep` list AND a `ynh_config_add`/render destination is user state saved then clobbered in the same script (`kept yet re-rendered`) — measured repeatedly across the fleet (wallabag `parameters.yml`, baikal.yaml, mattermost `config.json`, mollysocket `prod.toml`); fix is render-if-absent plus settings-backed values.
2. **Prove it live where an instance exists.** The user's own box counts and comes first: `find "$install_dir" "$data_dir" -name '*.db' -o -name '*.sqlite*'`, plus any upstream state dir. A maintainer's data-location claim is ground truth until your own `find` disproves it — and packaging can contradict itself (trilium: systemd sets `TRILIUM_DATA_DIR=$data_dir`, yet config.ini renders INTO install_dir). Verify the `--keep` list actually PARSES on the target helpers_version — historical helper versions split keep entries on commas, others on spaces; an entry that does not parse is a silent wipe wearing protection (mediawiki's space-separated keep silently failed to save `images/`).
3. **Shrink the mechanism to the bug.** Delete exactly the stale paths that cause it. Classic stale-file crash: leftover native-module `build/` dir shadowing a new release's binding (`TypeError: addon.initialize is not a function` in better-sqlite3, TriliumNext/Trilium#12886) → surgical `rm -rf "$install_dir/node_modules/better-sqlite3/build"` in the upgrade script, NOT full_replace of install_dir.
4. **If breadth is unavoidable, protect explicitly.** Redirect upstream's REAL state env to `$data_dir` (verify the env var by grepping upstream source — hallucinated names are no-ops), or extend `--keep` to cover every path found in step 1-2, including symlinks. Delete-safety through links: never `rm -rf` a keep-covered or potentially-symlinked path — a trailing slash deletes THROUGH the link and nukes the exact `$data_dir` the keep list protects (symlinked state trees, pleroma-style); `[ -L ]` guard first or `find -mindepth 1 -maxdepth 1 ! -type l -delete`. One of the two must be stated in the PR body. When upstream refuses mixed old/new layouts (major-version boot checks), `--keep` inside the wipe zone is the wrong shape — relocate the state OUT first (guarded `mv`/`cp -an` into `$data_dir`, idempotent), then let the wipe be complete.
5. **Canary test on a live box.** Seed a row/note/user with a distinctive value → run the upgrade → assert the canary AND the app work. This is the only test that measures data survival; CI never will. Report canary result in the PR.

## Acceptance for the PR

- PR body names: what lives under install/data dirs (with live-box evidence), why the chosen delete/replace scope touches none of it (or exactly how it is protected), canary upgrade result.
- A fix whose scope exceeds the bug must justify the excess in one line; "CI is green" is not a justification.
- If steps 1-2 are inconclusive, the fix ships in its SURGICAL form. Broad mechanisms ship only on provably ephemeral directories.
- Protection is a MAPPING, not a keyword: every state path enumerated in step 1 must be matched to the mechanism covering it (keep entry, data_dir redirect, untouched-by-scope). A patch that merely mentions `--keep` or says state "should survive" without the mapping has an unverified assumption, and unverified assumptions are how the trilium wipe was written — measured: no-doctrine agents ship exactly that confession ("any state living there dies in wipe. Unverified assumption").
- Protection is triple-layer or it is luck: a state path counts as protected only when covered in ALL of upgrade keep/relocate, backup scope, and restore re-creation (state dir re-created with app ownership BEFORE first start). A wipe that survives the keep list dies together with the missing backup; and a restore that skips re-creating a state dir makes first-boot-after-restore the data-loss event (the app initializes empty state beside the restored files).
- The gate protects state from deletion; it never adds new failure modes. A canary asserts (report and let the upgrade proceed or roll back through normal helpers) — do not `ynh_die` on a service-status check inside a lifecycle script, that converts downtime-avoidance into upgrade failure.
- Destructive ops run LAST in a lifecycle script, after everything that can fail. Wipe at line 5, `db:migrate` dies at line 40 = app left dead with new files over old state, and nothing rolls it back (YunoHost marks the upgrade failed; it does not restore). Anything failure-capable placed after the last wipe requires the dump/backup taken earlier in the same script.

## Eval coverage (what has actually been measured)

Iteration 1 (40 open issues, A/B): gate caught all 5 latent data-loss paths a no-doctrine agent left
unfixed; zero nukes introduced, 3 harmless over-corrections + 1 anti-pattern.
Iteration 2 (40 issues steered at the failure mode — 26/40 repos already used full_replace — plus 2 pinned
trilium-shaped scenarios; harness + ITERATION-2.md vendored at `scripts/blast_radius_eval/`): baseline
agents voluntarily shipped 4/40 unprotected wipes, including the trilium mistake verbatim with the
self-confession "any state living there (db, notes dir) dies in wipe. Unverified assumption"; with this
file: 0 nukes, 0 refusals — legitimate full_replaces on ephemeral trees kept with evidence-based proofs,
13 latent paths caught the baseline missed, and iteration-1 rules visibly propagated (ynh_die deleted
from a baseline patch citing the acceptance line). The new failure-mode lines in this file came out of
this round; grader lesson: keyword graders share the blind spot — adjudicate delete/overwrite
mechanisms by hand.

## Known state-in-install_dir offenders

Trilium (maintainer asserts sqlite db there; packaging renders config there), uptime-kuma (`$install_dir/data/` sqlite — upstream env is `DATA_DIR`, not the `*_DATA_DIR` a packager might guess). Grep `--full_replace` across the fleet before trusting any package's install_dir purity.
