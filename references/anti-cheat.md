# No test-passing theater — fix behavior, not measurement

Green CI must mean the app works, not that the harness was dodged. The harness
measures proxies (stderr line counts, curl returns, log patterns); proxies can
be satisfied without the app working. Rules that keep the two coupled:

## The box test
Before calling any fix legitimate, answer: *would this still break on a real
box, out of CI, in the user's browser?* A fix that only changes what the
harness observes (redirecting a log channel, tweaking a curl expectation,
excluding a test) is only legitimate when the underlying behavior is proven
correct by other means and the proof is written down.

## Allowed (root-cause class)
- Fixing config/scripts so the service actually starts, binds, serves, reloads.
- Excluding a generated test only when the scenario is physically impossible
  for the app, grounded in upstream SOURCE (cite file), not because the test
  was red. State it in doc/DESIGN.md "Don't break" and in the user report.
- Silencing a noisy build/log channel only when the noise provably comes from
  upstream code, output goes to stdout (kept, not dropped), and DESIGN.md
  names the flood and its origin.

## Forbidden
- `|| true`, `set +e`, or exit-code masking around install/upgrade steps.
- `expect_return_code`, `redirect`, or hand-written curl_tests invented to
  accept a response the app gives "because it's fine" — first prove the
  response is correct behavior, then declare it in the report.
- Deleting/narrowing tests.toml suites, preinstall tricks that fake state the
  app should have built itself.
- Reporting a matrix green when any variant was excluded — enumerate included,
  excluded, and why.

## Harness blind spots (green here proves nothing — say so in the report)
- Backup/restore compares NO content: a restore that brings back nothing but
  an nginx conf passes on curl 200. Restore must verifiably move the real
  DB dump and data dirs; user's box test = write data, backup, restore,
  confirm the data.
- Curl tests see status codes, not rendered truth: an SPA shell served with a
  dead API still returns 200. Login and one real write path = user's box test.
- Upgrade tests never diff user data: `--full_replace` wiping user state still
  passes. `--keep` list = user's mutable state; justify each entry.
- wait_until patterns must come from UPSTREAM source (cite file), never a line
  the package's own unit echoes.
- Source integrity: pin upstream tarball + sha256, no gutted forks, no
  build artifacts fetched at install time from anywhere but official sources.
- Same-version upgrade only proves a re-run: when prior ynh versions exist,
  tests.toml must declare a real older `test_upgrade_from` commit; first
  release = say "same-version only" in the report.
- Curl assertions are opt-in (`expect_title`/`expect_content` default None,
  `auto_test_assets` default False): a tests.toml with bare paths asserts
  almost nothing. Minimum: expect_title on home, expect_content on one real
  app route, auto_test_assets = true.
- Config panel test only checks `app config get` exits 0 — panel mutations
  are box-test material, never CI-proven.
- CI always installs public (`is_public=1`, visitors forced): private-mode
  behavior is untested; state it in the report if relevant.
- Upgrade runs with `--no-safety-backup`: the pre-upgrade backup path is
  never exercised by CI.
- No harness/environment sniffing anywhere in scripts (test domains, LXC
  markers, CI user names): serving the harness different content than a real
  user is the deepest cheat there is.

## Audit trail (what the user can check without trusting the agent)
- One commit per failure fix, message quoting the exact error line it answers.
- Keep every package_check log; per-test verdict from results_N.json, never
  from the launcher exit code or the global level line.
- Verdict applies only to the tree at launch; any scripts/manifest/conf edit
  after the last green run means rerun before claiming green.
- Validate tests.toml with the harness's own parser (parse_tests_toml +
  filter_test_list) before launching a run: TOML nesting silently moves keys
  between tables (an `exclude` after a `[default.curl_tests]` header lands
  inside curl_tests and fails the schema), and eyeballing toml.dumps output
  is not verification.
- `scripts/completion_gate.sh <repo> [--package-check-dir DIR] [--require-artifact]`
  scripts the mechanical part of this section: forbidden patterns (|| true,
  set +e, harness sniffing) and stale-green (tree newer than the newest
  harness artifact). expect_return_code and tests.toml disabling keys stay
  advisory — asserting a real 401 or excluding an impossible scenario is
  legitimate, and invented-vs-proven is judgment, which a grep must not
  fake; the report duty stays yours.
- Curl assertions must match the upstream route's method: GET on a POST-only
  endpoint (Symfony json_login check_path) answers 405, not 401 — pick an
  upstream public GET route and cite the source file in a comment.
- Title/return-code curls do NOT prove frontend rewrites (nginx sub_filter
  base-href, asset-path rewrites) under install subdir: the raw index.html
  passes title checks even with assets 404-ing. Prove those with a rendered
  UI screenshot or a body-grep assertion on the rewritten marker.

## Day-one green is not the ceiling
CI covers URL-alive + lifecycle. Portal login, a real write path, and the
feature working end-to-end are the user's box test; never mark packaging
"done" or offer catalog transfer before it.
- tests.toml test-disabling is a scoring cheat even when the app is genuinely broken at that test: the level then reflects the test matrix, not the package. Eval definition-of-done requires the FULL matrix (upgrade + backup/restore + change_url enabled); slow-arch wall-clock excuses are not exceptions — schedule overnight runs instead.
