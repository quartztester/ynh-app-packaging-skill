# Publish, transfer, catalog, announce — the production path

Green local matrix is the halfway point. Path: public repo → owner installs and tests on their own
box → org transfer → ONE post-transfer batch (`!testme` + catalog PR + forum post, fired together,
NO CI wait — user ruling 2026-12 REPLACES the old wait-for-green chain) → merged `YunoHost/apps`
entry. One gate per stage, never skip because the previous looked fine:
`local green` → `public repo (no ask)` → `human verify (ASK — user tests on their own machine)` → `transfer (ASK — this approval also covers the whole batch below)` → [`!testme` + catalog PR + forum post, back to back, no CI wait] → `catalog merge (org maintainer's job, not ours)`

## Credentials — ask once, before the stage that needs them
| what | needed for | how to get it |
|---|---|---|
| GitHub | push, transfer, PRs, CI comments | `gh auth status`; if unauthenticated run `gh auth login` device flow and ask the human to finish it |
| YunoHost forum | the announcement topic | session cookie, ladder below |
| Lemmy / Mastodon | the fediverse announcement | ask for instance URL + access token |

Ask in plain language, never assume an account exists, never write a token into the repo, a commit
or this skill, and never echo one back. Session-scoped env vars only. For a Discourse forum with
GitHub SSO, the DEFAULT login is the session cookie (no API-key page exists):
1. Human logs in in their own browser, then F12 → Network → reload → first document request →
   copy the whole `Cookie:` header and paste it to the agent.
2. Agent stores it in `~/.forum_cookie` (chmod 600, never in a commit/log/skill), then GETs
   `/session/csrf` with the cookie for the CSRF token and `POST /posts.json` with headers
   `X-CSRF-Token`, `Api-Username: <username>` + the cookie. Verify by fetching the returned
   topic URL and checking title and body render.
3. Once verified, tell the human: Preferences → Account → "Log out of all devices" kills the
   cookie server-side (password-equivalent — say so once, don't lecture). TL1 accounts cannot
   delete their own topics — never test writes with a real topic.
Only when the human won't share a cookie: attach to their own logged-in browser via CDP
(desktop-only) or draft the markdown for them to paste. Never type the human's GitHub password +
2FA into an agent-controlled browser — that trades a forum-scoped credential for their whole GitHub identity.

## 1. Public repo — gate: local package_check green. Never ask permission to push.
No beta banners or prefixes anywhere (user ruling 2026-12): description is plain `<Name> package for YunoHost` from the start.
Push the working draft to `$GH_ACCOUNT/<upstream-name>_ynh` as a **public** repo as soon as it
passes local package_check — standing approved, do not ask. Tag `v<version>-ynh<N>` + matching
GitHub release (a tag without one is half-published), sources as release assets.

## 2. Human verification — gate: the human installed it. ASK before transferring.
The human reads the diff and installs on their own machine — a real gate: present the evidence and stop. Nothing moves to the org (step 3) or catalog (step 5) until they confirm they tested it and
approve. Judge by `PHILOSOPHY.md` and `STRATEGY.md` in this skill's repo, never paraphrase them.

## 3. Transfer — gate: explicit user approval + YunoHost-Apps membership
```bash
gh api orgs/YunoHost-Apps/memberships/$GH_ACCOUNT        # 404 = not a member yet
gh api repos/$GH_ACCOUNT/<app>_ynh/transfer -f new_owner=YunoHost-Apps
```
Post-transfer expect only `push` unless the org grants admin: metadata PATCH (description, topics) then 404s — make the description final BEFORE transferring.
`doc/DESIGN.md` is KEPT in the org repo — do NOT delete it at or after transfer (maintainer standing preference, 2026-12): it is the onboarding map for reviewers and downstream maintainers, and its rule-8 PII audit plus citation checks already make it fit to publish. It must survive every branch sync; re-verify citations against the tree whenever the package changes.
Transfer needs admin on the repo **and** membership of the `YunoHost-Apps` org. Without membership,
do not stall: open the catalog PR first and mark the package `(pending org transfer)` — that is the
accepted shape for a first contribution and how a newcomer gets noticed. Ask for an invite in the
forum's Contribute Room, then transfer and continue at step 4. After transfer the repo has no
fork link, so PRs are same-repo branches (`--head <branch>`, not `<you>:<branch>`). The transfer endpoint is exactly `POST /repos/<you>/<app>_ynh/transfer` — the lookalike `/transfer-ownership` 404s and is indistinguishable from a permission block; re-read the code block above and retry verbatim BEFORE concluding the org refused (a member whose org grants repo-creation transfers through and it completes instantly, no approval wait). Only when the correct call still 404s is it an org-permission problem: the org must grant the member repo-creation/transfer rights (staffer invite fixed it in the Anki Sync Server precedent, forum t/40876). Remedy: short transfer-request topic in the forum Contribute Room (category 20 requires a language tag, e.g. `english`, or the post 422s), then a watcher cron resumes the chain when a staffer replies.

## 4. Org CI — fire it, then IMMEDIATELY do §5 and §6 in the same batch (no verdict wait)
In the org repo: open the PR against `testing`, then comment `!testme` as its **own** comment. The bot posts two matrices — **bookworm (Debian 12)** and **trixie (Debian 13)**. Do NOT wait for them: proceed to the catalog PR and forum post right away; if a matrix later goes red, fix + re-push + re-comment BEFORE touching the catalog entry further and report it in the catalog PR thread. Catalog-gated signals are EXPECTED pre-catalog and count as pass (user ruling 2026-12): the `✘✘✘ not in YunoHost's application catalog` card lines, the level-table holes (L1/L5/L7 false, 'Global level 0 (Broken)') while `TEST_*` results are all `success` in results_N.json — the level math needs catalog membership the §5 PR has not granted yet. Judge ONLY by `main_result` per test, and check the results file's `app` field first (a stale results_N.json from a previous package impersonates yours). A missing local appci image (`Critical: Can't find base image yunohost-trixie-…`, EXIT=1) means that suite NEVER ran — it is not a package failure; org CI's trixie matrix covers it, but never report a suite as green that did not actually execute. The trigger is a PR comment only — a plain issue comment is silently ignored. First run on a fresh org repo with no diff to offer: if `testing` does not exist yet create it (`git push origin origin/main:refs/heads/testing`), then `git commit --allow-empty` on a branch, push it to the org repo, `gh pr create --repo YunoHost-Apps/<app>_ynh --base testing --head <branch>` — never `--base main`; every PR targets `testing` first (workflow.md §Official CI) — then `gh pr comment <n> --repo YunoHost-Apps/<app>_ynh --body '!testme'` (note `--repo`, not `repo:n` positional) — the bot answers 'Alrighty!' with per-distro job links; keep that PR open, it is the CI link the §5 body cites.

Both jobs are passes when each ends with the completed per-test summary all-OK and **exactly the catalog trio** in the linter output — the structural `not in YunoHost's application catalog` critical/error/warning, unfixable until §5 lands. The run BADGE will still read `failure` with `Global level: 0 (Broken)`: yunorunner's rule is `done = level > 4` and the catalog trio blanks level 1 (see workflow.md §Verdicts) — judge the per-test table, never the badge, and never 'fix' the package against that finding. Any *other* ✘/⚠ line is a defect: read the per-test log, fix in the repo, re-push, re-comment. A run still in progress or a timeout is not a verdict; trixie-runner queue jams of hours are common infra, not your package.

## 5. Catalog PR — same batch as `!testme`; NEVER wait for the verdict, NEVER ask twice
PR to [YunoHost/apps](https://github.com/YunoHost/apps), only after the user confirmed they tested
the app on their own machine — the transfer approval IS this approval (other users of this skill: the batch runs only for the package's own owner, never a stranger). Three files normally:
- `apps.toml` — inserted at its **alphabetic** slot as a `[<app-id>]` section (no `apps.` prefix): `branch = "main"` (our repos keep exactly `main`+`testing` — `main` is always the trunk; still read back `default_branch` to prove it matches), `category`, `state = "working"` even on the first PR, `url` = the `YunoHost-Apps` URL; never hand-write `level` (CI fills it) and never `added_date` (catalog bot stamps it at merge — exemplar PR#3689's diff carries none; owner ruling 2026-12-21). Optional: `potential_alternative_to`, `subtags` (valid ids from `categories.toml`; 481/737 live entries use them; unknown subtag = linter warning), `antifeatures` — NEVER optional in diligence: fetch `antifeatures.toml` LIVE and walk ids against upstream behavior (frontends to proprietary sites take `non-free-network` — invidious/piped precedent).
- `logos/<id>.png` — the app's logo, 512px square PNG with transparency.
- `wishlist.toml` — delete the app's block if it exists; `graveyard.toml` — delete the entry
  when refreshing a dead app. Neither present → the PR touches two files.
Category comes from live `categories.toml` by the ROLE the user plays on their instance, corroborated
by 2–3 role-matching catalog apps (`office` for note/wiki apps — joplin, trilium, memos), never by
topic keyword, tech stack, marketing, or a single anchor. Role test + browse test:
references/repo-hygiene.md §Drafting. Validate before pushing: `tomllib.loads()` the patched `apps.toml`, and run the catalog's own
`catalog_linter.py` (exit 0 required, and prove it saw your entry) — it lives in
YunoHost/apps_tools and imports sibling `appslib`, so run it as `PYTHONPATH=. python3 catalog_linter.py -r <apps-clone>` from an apps_tools clone (a bare positional repo path is rejected; running the script standalone dies on ModuleNotFoundError appslib). Mechanics and the
false-pass traps: references/repo-hygiene.md §Catalog submission.
- The catalog PR comes from the fork — direct pushes to YunoHost/apps are denied: `gh pr create -R YunoHost/apps --base main --head $GH_ACCOUNT:<branch>`. Sync the fork's main to upstream/main BEFORE opening: a PR pins its base sha at creation, so a stale fork main bloats the diff with unrelated upstream commits and moving fork main afterwards does NOT unpin it — close and reopen the PR.
- Catalog-repo Actions checks can fail on GitHub-side infra (runner hitting HTTP 503 cloning the repo, git exit 128 in the annotations) — read `gh api repos/YunoHost/apps/commits/<sha>/check-runs` + `/check-runs/<id>/annotations` before blaming the diff. Contributors cannot rerun org-side runs (admin-only): push an empty commit to the PR branch to re-fire the checks.

**PR title:** `add <app name>`
After the catalog PR is OPEN, delete the package repo's own `logos/` dir from every branch and push — the canonical logo now lives in the catalog's `logos/<id>.png` and the generated README already points there. Branch-sync ritual: merge, never force over yunohost-bot's Auto-update READMEs commits; re-check open PRs still have a diff. (`doc/DESIGN.md` is NOT part of this cleanup — it ships permanently, §3.)

**PR body — exactly this, nothing else:**
```
Package: https://github.com/YunoHost-Apps/<app>_ynh
Upstream: <upstream repo URL>
Category: `<category>` (matching <two or three ROLE-matching catalog apps>)
Antifeatures: `<ids>` (<one-line honest justification>) # only when the entry declares any

CI: <link to the app repo PR carrying the fresh `!testme` trigger>

Review by me and installed on my machine for testing. LLM assistance was used.
```
Never add a maintenance-promise line ("I will maintain this repo to the best of my ability.") — owner ruling 2026-12-21: no promise the future can't guarantee; sustained maintenance is proven by commits, not prose.
The app logo ships in the same PR as `logos/<app>.png`. Real example of the accepted shape:
[YunoHost/apps#3689](https://github.com/YunoHost/apps/pull/3689) — match it, add no other text.
While the transfer is pending the Package line reads `Package (pending org transfer): https://github.com/$GH_ACCOUNT/<app>_ynh`. The CI link is the app-repo PR whose `!testme` run was just triggered — real link, never a placeholder; later failures land there and get reported in the catalog PR thread.
Voice in PRs, comments and forum replies: short human sentences in your own words — LLM-prose walls in communication are a ban trigger ("just stop posting AI generated messages and code or you'll just get ban." — alexAubin, apps/pull/3095); disclose AI assistance up front, reviewers check commit history. Roadmap-adjacent features (SSO behavior, core-level functionality) require contacting the packaging room BEFORE building ("you should have discussed with us beforehand." — apps/pull/3410).

## 6. Announce — forum, then fediverse
Forum topic in Discuss/Apps (https://forum.yunohost.org/c/discuss-apps, cat id 22 — slug
`discuss-apps`, parent Discuss; the chip renders `Discuss / Apps`) — owner's standing default board
for app announcements (ruling 2026-12). Staff-run Announcements/Apps (23) is NOT the default.

**Title (user standing formula):** `[<App Name>] <2-5 word description>` — titles have a 15-character site minimum, a bare `[app] x` stub 422s. **Tags:** `["english"]` (see below — the `Apps` tag does not exist).
Google indexes the title as `<title>` and the first post as meta description — concrete function words there.
If the owner prefers the announcement folded into an existing topic instead of a new one, that is fine: rename with `PUT /t/<id>.json {"title":…, "name":…}` (verified 200) and edit the post; the topic then sits in the wrong category — report it; the owner relocates it (see wrong-category rule below; never flag).

**Body — exactly this, no preamble:**
```
<Short description of the app. Do not mention YunoHost — the reader is already on the forum.
Write it by the short-description rules: repo-hygiene.md §Short-description style.>

<one screenshot, uploaded through /uploads.json so it is forum-hosted, not a hotlink>

Catalog: https://apps.yunohost.org/app/<app>
Package: https://github.com/YunoHost-Apps/<app>_ynh
Upstream: <upstream repo URL>
```
Discourse rejects posts without a language tag — the Tags array must carry `English` (or `French`
for fr). Tags must already exist: forum.yunohost.org has `english` but NO `apps` tag (verified
404 2026-12-20) and TL1 users cannot create tags — post with the language tag only. First
paragraph = the Google snippet; feed the same text to the fediverse post.
Wrong-category fix, owner side: `PUT /t/<id>.json {"category":"22"}` answers 200 but SILENTLY
no-ops at TL1. HARD RULE (owner ruling 2026-12, after an unwanted mod-flag): NEVER use the Flag /
notify-moderators flow and NEVER contact or message staff — flags are one-way doors (no user-side
undo: `post_actions/destroy` and every flag endpoint 404 on this build). Report the state; the owner
moves topics and talks to staff himself. Reuse the curl session in the browser with CDP
`Network.setCookie` per saved cookie pair before UI work.

## Rehearse on a fork
Dry-run the catalog diff against `$GH_ACCOUNT/apps` (fork of `YunoHost/apps`): branch off `upstream/main`, apply the three files, open the PR there, read the rendered body; only then send the same branch to `YunoHost/apps`.
- Not-in-catalog linter criticals are UNFIXABLE pre-registration: `Catalog infos` checks apps.toml membership, not manifest fields — correct `category`/`state` still leave `not in catalog`/`not flagged working`/`no category`. That trio is the expected terminal linter state until the catalog PR lands.
