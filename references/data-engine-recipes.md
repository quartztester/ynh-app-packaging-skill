# Storage engines, runtimes and JVM-class recipes

Engine-class builds: their own kernel/backup/lifecycle rules, no web panel.

## BEAM/Erlang releases under YunoHost
- Never run `bin/<app> eval/version` from YunoHost's script CWD (`/var/cache/yunohost/app_tmp_work_dirs/app_*`, root 700): the VM crashes at boot with `Kernel pid terminated (logger)` / badarg persistent_term code_server. Always `cd '$data_dir'` inside the exec-as-app subshell first.
- `systemctl start` returns before the BEAM finishes booting (~20s cache warmers). Probe a public HTTP route in a curl loop (e.g. `/js/script.js`), not /health (may redirect pre-first-launch) and not systemctl state.

## ClickHouse
- `https://packages.clickhouse.com/deb/archive.key` is DEAD (404). Key `8919F6BD2B48D754` from `hkp://keyserver.ubuntu.com:80`; `gpg --export` includes signing subkey `3E4AD4719DDE9A38` which signs InRelease. Mirror the armored export to a stable HTTPS URL (GitHub release asset) for manifest `apt.extras.key`.
- users.d password changes need `systemctl restart clickhouse-server` (in-memory auth) — restart after writing the XML in install AND restore.
- CH never logs 'Ready for connections' to the journal; Type=notify means systemctl start blocks until ready — don't use --wait_until.
- Dump tables per-table `FORMAT Native`, excluding MaterializedView/View engines; skip empty dump files on restore (NO_DATA_TO_INSERT).

## OpenSearch / JVM search engines (blind run verified level 8 + stage-2 vs official opensearch_ynh, 2026-12-03)
- Source: full-distribution tarball from `artifacts.opensearch.org` (per-arch url+sha256; ships its own JDK → `OPENSEARCH_JAVA_HOME=__INSTALL_DIR__/jdk`, no apt java). No GitHub release assets → the autoupdate machinery does not apply: plain manual version bumps in the manifest (the `-min` flavor died after 2.19).
- Heap: `heap_size` setting defaulted to RAM/2 clamped 512m–1g via `ynh_app_setting_set_default`, rendered into templated jvm.options (`-Xms__XMS__`/`-Xmx__XMX__`); official ships a config_panel.toml + scripts/config for runtime tuning instead — defensible fork either way. `ram.build`/`ram.runtime` must be MEASURED from package_check's peak-RAM line (blind peak 1404 MB; official manifest undersells 600M).
- Upgrade output gate: CI fails with `Error: There's A SHITLOAD of warnings in the output !` when `--full_replace` re-extract re-ships upstream default `opensearch.yml`/`jvm.options` — `ynh_config_add` sees foreign content at its destinations and dumps hundreds of checksum-diff lines to stderr. `rm -f` the tarball's defaults at exactly those paths right after `ynh_setup_source`, BEFORE rendering. Any tarball that bundles default configs (JVM and friends) needs this in upgrade.
- Kernel: ship best-effort `/etc/sysctl.d` drop-in `vm.max_map_count=262144`; render `node.store.allow_mmap` from the LIVE `/proc/sys/vm/max_map_count` (containers often below threshold → `false`/niofs). Production mode + bootstrap checks activate ONLY on non-loopback bind — loopback `network.host` keeps them off; never expose the port.
- systemd JVM lifecycle (official, battle-tested): `SuccessExitStatus=143` (JVM exits 143 on SIGTERM — without it every stop logs as failure), `KillSignal=SIGTERM`, `KillMode=process`, `SendSIGKILL=no`, `TimeoutStopSec=0`, `TimeoutStartSec=75`, `RuntimeDirectory`, PID file, `OPENSEARCH_SD_NOTIFY=true`. JVM JIT needs W+X: NO `MemoryDenyWriteExecute`, no SystemCallFilter deny-list. `Environment=OPENSEARCH_TMPDIR` under data_dir; gc.log/HeapDumpPath need absolute /var/log paths (upstream defaults are CWD-relative); `LimitNOFILE=65535`.
- Backup: whole install_dir (~1 GB — restore must not refetch sources) + data_dir; raw hot copy of indices needs a documented stop-before-backup caveat in doc/ADMIN.md (or use the snapshot API).
- API-only/daemon doctrine: `ldap = "not_relevant"`, `sso = "not_relevant"`, no screenshots (empty is fine) — the CI URL check passes on a bare JSON endpoint; `WARN auto_test_assets` is noise. multi_instance: two ~1.4 GB JVMs overflow the CI VM → exclude `install.multi` in tests.toml with the RAM reason as comment.
