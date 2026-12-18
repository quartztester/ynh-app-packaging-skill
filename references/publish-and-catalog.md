# Publish, transfer, catalog, announce — the production path

Green CI is the halfway point. A package becomes a catalog app only after a public repo, a human
who installed it, an org transfer, two green org-CI jobs, a merged entry in `YunoHost/apps`, then
an announcement. Each stage has one gate — never move forward because the previous looked fine:
`local green` → `public repo (no ask)` → `human verify (ASK — user tests on their own machine)` → `transfer (ASK)` → `org CI` → `catalog PR (ASK)` → `announce`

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
(desktop-only) or draft the markdown for them to paste. Never type the human's GitHub password
+ 2FA into an agent-controlled browser — that trades a forum-scoped credential for their whole
GitHub identity.

## 1. Public repo — gate: local package_check green. Never ask permission to push.
Push the working draft to `$GH_ACCOUNT/<upstream-name>_ynh` as a **public** repo as soon as it
passes local package_check — standing approved, do not ask. Tag `v<version>-ynh<N>` + matching
GitHub release (a tag without one is half-published), sources as release assets.

## 2. Human verification — gate: the human installed it. ASK before transferring.
The human reads the diff and installs on their own machine — a real gate: present the evidence and
stop. Nothing moves to the org (step 3) or catalog (step 5) until they confirm they tested it and
approve. Judge by `PHILOSOPHY.md` and `STRATEGY.md` in this skill's repo, never paraphrase them.

## 3. Transfer — gate: explicit user approval + YunoHost-Apps membership
```bash
gh api orgs/YunoHost-Apps/memberships/$GH_ACCOUNT        # 404 = not a member yet
gh api repos/$GH_ACCOUNT/<app>_ynh/transfer -f new_owner=YunoHost-Apps
```
Immediately after the transfer, delete `doc/DESIGN.md` on every branch of the org repo (main and testing) and push — the org repo carries only what reviewers and downstream maintainers need; DESIGN.md is the agent's private authoring map. Verify per-branch with `git ls-tree origin/<branch> doc/`, and re-check any open PR still has a diff after the branch sync.
Transfer needs admin on the repo **and** membership of the `YunoHost-Apps` org. Without
membership, do not stall: open the catalog PR first and mark the package `(pending org
transfer)` — that is the accepted shape for a first contribution and how a newcomer gets
noticed. Ask for an invite in the forum's Contribute Room, then transfer and continue at step 4.
After transfer the repo has no fork link, so PRs are same-repo branches (`--head <branch>`, not `<you>:<branch>`).

## 4. Org CI — acceptance is two jobs, one warning each
In the org repo: open the PR against `testing`, then comment `!testme` as its **own** comment. The bot posts two matrices — **bookworm (Debian 12)** and **trixie (Debian 13)**.

Both jobs are passes when each ends green with **exactly one package_linter warning**:

```
not in YunoHost's application catalog
```

That warning is structural — the app cannot be checked against a catalog it is not in yet. Any
*other* ✘/⚠ line is a defect: read the per-test log, fix in the repo, re-push, re-comment.
Judge the completed per-test summary; a run still in progress, a timeout, or the first SUCCESS
banner in the log is not a verdict.

## 5. Catalog PR — gate: explicit user approval + catalog_linter exit 0
PR to [YunoHost/apps](https://github.com/YunoHost/apps). NEVER open it before the user confirmed
they tested the app on their own machine and explicitly approved the PR. Three files normally:
- `apps.toml` — inserted at its **alphabetic** slot: `branch`, `category`, `state = "working"`, `url` = the `YunoHost-Apps` URL.
- `logos/<id>.png` — the app's logo, 512px square PNG with transparency.
- `wishlist.toml` — delete the app's block if it exists; `graveyard.toml` — delete the entry
  when refreshing a dead app. Neither present → the PR touches two files.

Category comes from the catalog itself, not from the app's marketing: grep similar catalog
apps' `category` lines (`office` for note/wiki apps — joplin, trilium, memos, silverbullet).
Validate before pushing: `tomllib.loads()` the patched `apps.toml`, and run the catalog's own
`catalog_linter.py` (exit 0 required, and prove it saw your entry) — it lives in
YunoHost/apps_tools and imports sibling `appslib`, so run it as `PYTHONPATH=. python3 catalog_linter.py -r <apps-clone>` from an apps_tools clone (a bare positional repo path is rejected; running the script standalone dies on ModuleNotFoundError appslib). Mechanics and the
false-pass traps: references/repo-hygiene.md §Catalog submission.

**PR title:** `add <app name>`
After the catalog PR is OPEN, delete the package repo's own `logos/` dir from every branch and push — the canonical logo now lives in the catalog's `logos/<id>.png` and the generated README already points there. Same branch-sync ritual as the DESIGN.md deletion (merge, never force over yunohost-bot's Auto-update READMEs commits; re-check open PRs still have a diff).

**PR body — exactly this, nothing else:**
```
Package: https://github.com/YunoHost-Apps/<app>_ynh
Upstream: <upstream repo URL>
Category: `<category>` (matching <two or three similar catalog apps>)

CI: App has passed CI and follows example_ynh — <link to the app repo PR whose `!testme` run was green>

Review by me and installed on my machine for testing. LLM assistance was used.

I will maintain this repo to the best of my ability.
```
The app logo ships in the same PR as `logos/<app>.png`. Real example of the accepted shape:
[YunoHost/apps#3689](https://github.com/YunoHost/apps/pull/3689) — match it, add no other text.
While the transfer is pending the Package line reads `Package (pending org transfer): https://github.com/$GH_ACCOUNT/<app>_ynh`.
The CI link must point at a real green run — never ship the PR with a placeholder in it.
Voice in PRs, comments and forum replies: short human sentences in your own words — LLM-prose walls in communication are a ban trigger ("just stop posting AI generated messages and code or you'll just get ban." — alexAubin, apps/pull/3095); disclose AI assistance up front, reviewers check commit history. Roadmap-adjacent features (SSO behavior, core-level functionality) require contacting the packaging room BEFORE building ("you should have discussed with us beforehand." — apps/pull/3410).

## 6. Announce — forum, then fediverse
Forum topic in the Contribute Room (https://forum.yunohost.org/c/contribute-room). Announce only
after the catalog PR is open — the links are the point.

Google indexes the Discourse title as `<title>` and the first post as meta description — keyword
tagline titles in the Contribute Room pull 5–12k views; bare-name titles ~250.

**Title:** `[NEW APP] <App Name> – <keyword phrase naming the app category> for YunoHost` — ≤60
chars or Google truncates it; category words are what humans search.

**Body — exactly this, no preamble:**
```
<Short description of the app. Do not mention YunoHost — the reader is already on the forum.>

<one screenshot, uploaded through /uploads.json so it is forum-hosted, not a hotlink>

Catalog: https://apps.yunohost.org/app/<app>
Package: https://github.com/YunoHost-Apps/<app>_ynh
Upstream: <upstream repo URL>
```
The category requires a language tag (`en`, `fr`, …) — `"tags": ["en"]` or the API rejects the
post. First paragraph = the Google snippet, so load it with the category words there. Feed the
same text to the fediverse post on their Lemmy/Mastodon account.

## Rehearse on a fork
Dry-run the catalog diff against `$GH_ACCOUNT/apps` (fork of `YunoHost/apps`): branch off `upstream/main`, apply the three files, open the PR there, read the rendered body; only then send the same branch to `YunoHost/apps`.
- Not-in-catalog linter criticals are UNFIXABLE pre-registration: `Catalog infos` checks apps.toml membership, not manifest fields — correct `category`/`state` still leave `not in catalog`/`not flagged working`/`no category`. That trio is the expected terminal linter state until the catalog PR lands.
