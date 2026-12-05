# Blast-radius assessment — long-term maintenance doctrine

Invariant: a fix, upgrade, or enhancement NEVER overrides or loses user data. Not on the first upgrade, not on the tenth, not "temporarily until CI is green". Mechanism breadth is a risk decision, and this file is the gate for it. Applies to every change to an ALREADY-installed app's lifecycle scripts (`upgrade`, `remove`, `change_url`, config migration) — the maintenance half of packaging, where real users' data is already on disk. Initial packaging has no data to lose; maintenance always does.

## Why CI cannot be the gate

- `test_upgrade_from` boots a FRESH instance: zero user data before the upgrade. A data-wiping upgrade script passes the entire matrix. Green CI proves "boots on an empty box", never "data survives".
- The linter validates syntax; `--full_replace=1` is legal syntax. No upstream check knows app X's state layout.
- Human maintainer review is the only upstream gate, and it is knowledge-luck: it catches the wipe only when a reviewer happens to know where the app stores its database (trilium_ynh PR#136: `full_replace` fix reviewed "this passes ci but wipes the data").

Therefore: the author performs the assessment before proposing, because nobody downstream can.

## The gate — run it before writing any change that deletes or replaces more than the bug requires

Trigger classes: `--full_replace`, `rm -rf`/`ynh_safe_rm` of an install or data subtree, wipe-and-redeploy, directory re-creation, config overwrite of an app-managed file.

1. **Enumerate mutable state.** Upstream docs for db/documents/home paths; every `Environment=` line, `ExecStart` and `WorkingDirectory` in `conf/systemd*`; where templates render inside `$install_dir` (ynh_config_add destinations, symlinks); what the app writes at runtime (grep upstream source for write paths / data-dir env); the backup/restore scripts' own path list.
2. **Prove it live where an instance exists.** The user's own box counts and comes first: `find "$install_dir" "$data_dir" -name '*.db' -o -name '*.sqlite*'`, plus any upstream state dir. A maintainer's data-location claim is ground truth until your own `find` disproves it — and packaging can contradict itself (trilium: systemd sets `TRILIUM_DATA_DIR=$data_dir`, yet config.ini renders INTO install_dir).
3. **Shrink the mechanism to the bug.** Delete exactly the stale paths that cause it. Classic stale-file crash: leftover native-module `build/` dir shadowing a new release's binding (`TypeError: addon.initialize is not a function` in better-sqlite3, TriliumNext/Trilium#12886) → surgical `rm -rf "$install_dir/node_modules/better-sqlite3/build"` in the upgrade script, NOT full_replace of install_dir.
4. **If breadth is unavoidable, protect explicitly.** Redirect upstream's REAL state env to `$data_dir` (verify the env var by grepping upstream source — hallucinated names are no-ops), or extend `--keep` to cover every path found in step 1-2, including symlinks. One of the two must be stated in the PR body.
5. **Canary test on a live box.** Seed a row/note/user with a distinctive value → run the upgrade → assert the canary AND the app work. This is the only test that measures data survival; CI never will. Report canary result in the PR.

## Acceptance for the PR

- PR body names: what lives under install/data dirs (with live-box evidence), why the chosen delete/replace scope touches none of it (or exactly how it is protected), canary upgrade result.
- A fix whose scope exceeds the bug must justify the excess in one line; "CI is green" is not a justification.
- If steps 1-2 are inconclusive, the fix ships in its SURGICAL form. Broad mechanisms ship only on provably ephemeral directories.

## Known state-in-install_dir offenders

Trilium (maintainer asserts sqlite db there; packaging renders config there), uptime-kuma (`$install_dir/data/` sqlite — upstream env is `DATA_DIR`, not the `*_DATA_DIR` a packager might guess). Grep `--full_replace` across the fleet before trusting any package's install_dir purity.
