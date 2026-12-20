# Triage: why a `_ynh` repo lags upstream / is its auto-update bot dead?

Answer "why is <app>_ynh still on version X? are the bots broken?" from repo evidence, never recall. All steps are read-only `gh api` (PAT `$GH_TOKEN_FILE` via GH_TOKEN env).

## Recipe (each step settles one question)
```bash
export GH_TOKEN=$(cat "$GH_TOKEN_FILE")
R=YunoHost-Apps/<app>_ynh
gh api repos/$R/commits --jq '.[0:5][] | .sha[0:8]+" "+.commit.committer.date+" "+(.commit.message|split("\n")[0])'   # repo alive? when last touched?
gh api repos/$R/contents/manifest.toml --jq .content | base64 -d | grep -E '^version|\[resources.apt\]|packages'       # pinned version + apt deps
gh api repos/$R/contents/.github/workflows --jq '.[].name'                                                        # which bot infra exists
gh api repos/$R/contents/manifest.toml --jq .content | base64 -d | grep -n autoupdate                                # any [..sources.X.autoupdate] table? absent = central bot skips silently
gh api "repos/$R/actions/runs?per_page=10" --jq '.total_count'                                                    # 0 = bot never ran
gh api repos/$R/contents/scripts --jq '.[].name'                                                                  # sources.sh present?
gh api repos/<upstream>/releases/latest --jq .tag_name                                                             # what upstream actually is
```

## Decision table
- **No `scripts/sources.sh` + `[resources.apt] packages = "<pkg>"`** → the app installs the *Debian* package; there is nothing for any bot to update. The manifest version just mirrors what apt resolves to on the running Debian. The pin is Debian's, not the maintainer's. Upgrade path = OS migration (YunoHost major = Debian major), which bumps apt automatically with zero repo changes.
- **`updater.sh` is the only workflow file** → it's the stock template helper whose script body starts with `exit 1` ("Remove this exit command when you are ready"). If the stub is intact and `actions/runs` total_count = 0, the bot was never enabled.
- **The `Upgrade to vX` PRs are NOT repo-side** — there is no per-repo workflow or `auto_version.yml`; absent `.github/workflows` means nothing. A central script (`YunoHost/apps_tools/autoupdate_app_sources.py`) runs on YunoHost infra as yunohost-bot. Eligibility filter is in that script — read it before blaming the bot:
  1. catalog entry `state == "working"` in YunoHost/apps `apps.toml` AND repo URL under github.com/YunoHost-Apps;
  2. at least one `[resources.sources.X]` contains an `autoupdate` sub-table — `if any("autoupdate" in source ...)`. Without it the repo is skipped SILENTLY: no PR, no failed run, no trace in the repo. This is the most common reason a working catalog app sits N releases behind.
  Fix is one manifest line under the source table: `autoupdate.strategy = "latest_github_release"` (or `latest_github_tag`/`_commit`, gitlab/gitea/forgejo/webpage variants exist). Default asset `tarball` matches `/archive/refs/tags/<tag>.tar.gz` URL shapes. Upstream must be on the forge the strategy names (`latest_github_*` asserts `[upstream].code` starts with https://github.com/).
  Bot behavior to expect: ignores draft/prerelease releases and tags containing rc/beta/alpha/start; PR base branch is `testing` if it exists, else default branch.
- **sources.sh present with pinned url+sha256** → a real autoupdatable app; no bot config or dead bot is then the actual cause of staleness.
- **Why Debian can't just ship the newer major**: check the new major's library requirement vs bookworm's lib version (e.g. qBittorrent 5.x needs libtorrent-rasterbar ≥ 2.1; bookworm ships 2.0.x → not rebuildable into old stable). State this as the mechanism, not a maintainer failing.

## Debian-version-per-suite lookup (verified)
- Local box: `apt-cache show <pkg> | grep ^Version` (what YOUR installs get).
- All suites: `curl -s https://sources.debian.org/api/src/<pkg>/` → JSON list of version→suites (bookworm/trixie/sid/backports). Use this to say exactly which YunoHost/Debian release unlocks the newer version.

## Framing for the user
Report the verified chain: manifest pin == apt version == Debian suite version; bot status separately (stub + 0 runs); repo maintenance status separately (recent merged PRs ≠ version control — the maintainer may be active yet version-locked). Check YunoHost release status (forum/roadmap) before promising the OS-migration path is production-safe.

## Viability verdict: "is this random `_ynh` package working?"
Answer without installing anywhere: repo forensics plus a host-side build+boot of the pinned upstream. Static pass (`gh api`, all read-only):
```bash
gh api repos/$R/commits --jq 'length'                                         # 1-2 commits dated at creation = never maintained
gh api "repos/$R/actions/runs?per_page=1" --jq .total_count                   # 0 = the CI matrix never ran once
curl -s https://raw.githubusercontent.com/YunoHost/apps/master/apps.toml | grep -A6 '^\[<id>\]'   # absent = unlisted: no level, nobody validated it
```
Generator-boilerplate tells that settle "never actually written": manifest `id = "example"` or `code = "https://some.forge.com/example/example"`, README still saying "dummy description", `tests.toml` left as the sample comments. Dozens of autogen org repos never pass this bar — treat them as nonworking until proven otherwise, and say so rather than hedging.

Dynamic pass — far cheaper than a throwaway ynh install and it catches the deadliest failure class (service dies at boot):
1. Download the `[resources.sources]` pinned tarball (manifest carries the sha256; trust it).
2. Run `scripts/install`'s build sequence verbatim on the host (`ynh_nodejs_install` ≈ host node is close enough for a go/no-go build verdict: `npm install`, `bower install`, `grunt build`, …). Ancient toolchains often still build green on modern node — never assume breakage, run it.
3. Boot the built entrypoint with exactly the `Environment=` set from `conf/systemd.service` (`PORT`, `NODE_ENV`, …) and curl `/` plus one API route.
A hard-required env var the package never supplies surfaces instantly as crash text (`Error: ENV var "X" must be set!`) — a manifest with no matching install question means the packaged service crash-loops forever under `Restart=on-failure`: install "completes", app is dead. State the verdict as build-OK/boot-dead (or both green) and gate what the host pass cannot prove: ssowat/nginx wiring, subpath install, backup/restore.

## Org-wide duplicate / overlap scan
For "are there duplicate apps in <org>?" — dedup happens at the catalog gate, not the org: no two catalog entries share a repo URL, and duplicate candidates rot at level-0 outside the catalog. To enumerate what actually exists:
- Enumerate repos via REST pagination (`orgs/<org>/repos?per_page=100&page=N` until a short page) — never trust one `gh repo list` page, and expect the org count to far exceed the catalog count.
- Fetch every `manifest.toml` in parallel (`xargs -P16` against raw.githubusercontent, branch fallback master→main→testing), extract `id` + `[upstream] code`.
- Match on both. Normalize upstream URLs to FULL owner/repo — truncating to owner floods false positives (one owner legitimately ships dozens of apps: the six mautrix bridges, dumbware*).
- Classify every hit before reporting: accidental true duplicates (name-twin repos, same upstream, usually only one catalogued), deliberate version splits (`drupal7`, `elasticsearch7/8`, `invoiceninja5`, `grafana_v12` — legitimate coexistence), related-not-duplicate pairs (agent + server, UI + engine, fork + upstream), and unfilled-template garbage (everything colliding on `example`/`some.forge.com` — generator artifact, not a competitor).
- "Is the org just update PRs?" = open-PR mix: `gh api 'search/issues?q=org:<org>+is:pr+is:open&per_page=1' --jq .total_count` vs the same query with `+author:yunohost-bot` — the bot share is the auto-update proportion; new-app admission happens in `YunoHost/apps`, not org repos.

## Fleet audit: every `$GH_ACCOUNT` _ynh repo at once

For "audit all my packages / does anything need updating". Read-only; PAT from `$GH_TOKEN_FILE`, never printed. Parallelize per-repo calls (8 workers) and dump the results JSON to the workspace so the report is re-derivable.

### Procedure
1. Enumerate: ALL repos the account maintains = `api.github.com/users/$GH_ACCOUNT/repos?per_page=100` keeping `*_ynh` names, PLUS every catalog app in `YunoHost/apps` apps.toml whose manifest `maintainers` lists `$GH_ACCOUNT`. Catalog-backed enumeration is mandatory: after a transfer to the YunoHost-Apps org the `quartztester/<repo>` clone 404s and a personal-account-only sweep silently drops the package from every future audit. Clone from wherever the repo actually lives. Exclude unsuffixed repos — those are upstream apps the account owns (e.g. sveltia-cms-auth), not packages.
2. Per repo collect: default_branch; manifest.toml (default branch, fallback master/main) parsed for version, upstream.code, [resources.sources], [resources.apt]; root listing (conformance flags: tests.toml/LICENSE/README/logos/doc/conf); `.github/` listing + `actions/runs?per_page=1` total_count; upstream latest release else newest tag (from upstream.code or any source URL).
3. Classify the sourcing shape (table below), then compare pinned vs upstream and count the gap.
4. Catalog membership: fetch YunoHost/apps `apps.toml` once and grep `$GH_ACCOUNT` — matches are expected once any package was transferred to the org (maintainers field names the owner); those repos DO get dev CI and central-bot coverage. Repos still personal-only get zero bot CI, actions/runs = 0, and autoupdate strategies in their manifests are inert metadata. Report staleness of personal repos as fully manual, not as broken bots.
5. Cross-check the box: `unset PYTHONPATH; yunohost app list --output-as json` — report installed apps lagging their own repo HEAD (~ynhN behind) separately from upstream lag; both are actionable.
6. Report as one table grouped by verdict (behind / up-to-date / nothing-to-track) with gap counts, then housekeeping flags (docker-based package violating the native-only rule, conformance gaps). End with a bump-order proposal; pushes stay approval-gated.

### Manifest-parse gotchas
- Multi-arch sources live in `[resources.sources.main.amd64]`-style sub-tables — `sources.main.url` being empty does NOT mean "no sources"; descend into arch sub-tables before classifying, or pinned repos get misreported as sourceless.
- Normalize versions before comparing: strip `~ynh<N>`, leading `v`, prefixes like `i2p-`; compare numeric tuples, never raw strings.
- When counting release gaps from `/releases`, verify the pinned tag actually appears in the listed page. If it does not, the upstream mingles build artifacts/nightlies in releases — count via `/tags` filtered to a stable-tag regex instead (one router showed "100 newer releases" that was really one minor behind).
- Commit-pinned tarballs (`/archive/<sha>.tar.gz`): distance = index of the sha in `/commits?per_page=100`; sha absent from the page means >100 commits behind.
- Non-GitHub upstreams have metadata APIs — query them instead of reporting "unknown": maven `<release>` in the component's `maven-metadata.xml`, `meta.fabricmc.net/v2/versions/game|loader`, etc.
- v2 manifests hold `description` as a `{en=…, fr=…}` table — `len()` on the parsed value counts language keys, not characters; read `['en']` first.
- Packaging-v2 lifecycle scripts have NO `.sh` extension (`scripts/install`, `scripts/upgrade`; only `_common.sh` keeps one) — fleet greps requiring `.sh` silently match zero repos; check a known-good repo's actual paths before trusting any file pattern.

## Bulk-corpus fetch (mine a whole org, not just $GH_ACCOUNT)
For org-wide best-practice mining (corpus stats feeding CONTRIBUTION.md-style docs): enumerate `api.github.com/orgs/<org>/repos?per_page=100` across all pages; exclude `archived` repos (dead packages carry no practices worth copying) and unsuffixed helper repos. Prefer ONE codeload tarball per repo over per-file API reads (`https://codeload.github.com/<org>/<repo>/tar.gz/refs/heads/<branch>` — try main then master, fall back to a tarball of the tree SHA when both fail): one request, the entire tree (conf/, docs/, workflows/), and no API rate budget. Tree listings: `git/trees/HEAD?recursive=1` — a bare `?recursive` WITHOUT `=1` silently returns only the root directory and every depth-dependent stat comes back zero. Run downloads in-process (urllib + ThreadPoolExecutor inside one script), never as a per-file CLI loop — one tool invocation per file exhausts the per-block tool-call cap mid-corpus. Cache trees/manifests/tarballs under the workspace so a re-mine is a diff over the cache, not a fresh fetch.

### Corpus definition = the catalog, not the org listing
When a doc cites "the corpus", define it reproducibly: the YunoHost/apps `apps.toml` (raw fetch + tomllib) is the live catalog — crawl the repos IT lists, not the org's repo enumeration; org non-archived counts drift well above the catalog (org carries unpublished and half-dead repos), so an org-based number can never be re-derived by a reader. Record the corpus definition + audit date next to every number ("712 catalog-listed repos, re-audited <date>"). apps.toml entry keys: status lives in `state` (working/notworking/inprogress) — a `status` grep matches NOTHING; quality in `level` (0–8, absent on fresh entries); category in `category`. `git clone --depth 1` into a temp dir with ThreadPoolExecutor(16) mines the full ~700-repo catalog in minutes — fine for stat mining, cheaper to write than the tarball path.

### Re-auditing doc stats — parity and propagation rules
- PARITY: before replacing a previously recorded measurement (e.g. a comment-density median), replicate the ORIGINAL counting rules — same file set, same banner/ALL-CAPS exclusion regex, same thresholds. A re-measure with a different filter is not "new data", it is an incomparable number; report the discrepancy and leave the recorded bar in place unless parity proves it wrong.
- PROPAGATION: one stat often lives in several surfaces (CONTRIBUTION.md, CONTRIBUTION_fr.md, the SKILL.md references-index line, PHILOSOPHY.md body + sources list). After a re-audit, grep the old number and the old corpus size across the whole skill dir and land every hit in one commit — a stale twin in the fr doc or the index line survives forever otherwise.
- fr pairing: CONTRIBUTION_fr.md must receive the SAME numbers, not a translated snapshot of the old ones.
- HELPER-SURFACE FRESHNESS (feeds SKILL.md rule 0's environment guard): whether `helpers_version = "2.1"` is still current is checkable without a box — `api.github.com/repos/YunoHost/yunohost/contents/helpers?ref=<latest release tag>`; `helpers.v2.1.d` present there means the 2.1 pin stays valid on the newest YunoHost major, so "platform major bumped" alone does NOT invalidate the skill's version framing.

### Sourcing shapes (his repos — superset of the catalog decision table above)
- `[resources.sources]` + autoupdate strategy → bot-dependent in catalog repos; inert in personal repos (no CI).
- `[resources.sources]` pinned, no autoupdate → manual bump: new url + sha256 per arch, bump `~ynh<N>`. In catalog repos this also means the central bot skips the repo silently (see decision table above) — no PR will ever come.
- `[resources.apt] packages` → Debian pin; nothing repo-side to bump (see decision table above).
- deb URL + per-arch sha256 pinned as vars in `scripts/_common.sh` → manual bump in _common.sh.
- `ynh_apt_install_dependencies_from_extra_repository` in install → version comes from the upstream deb repo; bump the pin there.
- docker-compose + `:latest` image in conf/ → upgrades are image pulls, manifest version is self-assigned; flag against the native-only rule.
- No sources, no apt → config-only package; nothing upstream to track.

## Backfilling `autoupdate` across a fleet (apply + verify)
Strategy pick per source shape:
- tag tarball (`/archive/refs/tags/vX.Y.Z.tar.gz`) → `autoupdate.strategy = "latest_github_tag"` — one line, done.
- commit-pinned tarball, upstream has NO tags, manifest version already date-style → `latest_github_commit` (bot rewrites version to `%Y.%m.%d` of the newest commit, `force_version` overrides; bot runs these weekly only).
- per-arch release-asset sources → `latest_github_release` + `autoupdate.upstream = "<full forge URL of the ASSET's repo, not [upstream].code>"` + `[resources.sources.<id>.autoupdate.asset]` with one arch regex each, plus `autoupdate.version_regex` when the tag is not a bare version (Temurin `jdk-25.0.5.1+2` needs `'^jdk-(\d+(?:\.\d+)*)(?:\+\d+)?$'`).
- SKIP (record as skipped, do not force): apt/build-time sources (no pinned manifest source); assets the maintainer's own CI builds (bot cannot hash an asset that does not exist yet); asset URLs on forges absent from `STRATEGIES` (maven, plain HTTP) — leave those sources manual and autoupdate only the supported ones.

Pitfalls:
- Regex values containing backslashes MUST be TOML literal strings (single quotes) — double quotes raise `Unescaped '\' in a string` and the manifest dies at parse.
- autoupdate on a NON-`main` source leaves the app version untouched and bumps only `~ynh<N>`; expect "app version did not change" as the success line for runtime-only bumps (e.g. a pinned JRE beside an installer-versioned app).
- VERIFY before claiming fixed — run the bot's own generator against the patched clone:
  `git clone --depth 1 https://github.com/YunoHost/apps_tools /tmp/apps_tools && env -u PYTHONPATH /tmp/lintenv/bin/python /tmp/apps_tools/autoupdate_app_sources/autoupdate_app_sources.py <local-clone> --no-commit --no-pr` (`/tmp/lintenv`: venv with requests toml tqdm PyGithub; unauthenticated GitHub works, the auth warnings are harmless). Output `Apps updated: <repo> (X -> Y)` proves the strategy resolves end to end, sha256 included.
- That local run EDITS the clone's manifest in place (applies the whole bump) — `git checkout -- manifest.toml` after verifying, then commit only the autoupdate lines, or the push pre-empts the bot's own PR.
- After pushing manifest-only fixes, verify the remote via the API `contents/` endpoint (base64 content) — raw.githubusercontent serves stale CDN copies for minutes after a push and will contradict a successful `git ls-remote`.
