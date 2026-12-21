# Traps: start gate, config keep, backup artifacts

## Start gate race (helpers 2.1)
`ynh_systemctl --wait_until=` tailing an app log file is racy in CI (helper docs call the tail "not reliable"); install passes locally but times out (`didn't fully execute the action start`) in CI/subdir runs. Fix: log to journald (`StandardOutput=journal` in conf/systemd.service, no logrotate, no /var/log mgmt) and gate with `--log_path=systemd`.

## --full_replace re-extracts upstream's own config file
If the upstream tarball ships a file with the same name as a rendered config (e.g. `.env.production`), `ynh_setup_source --full_replace` overwrites the rendered file with the upstream one before `ynh_config_add` compares checksums → false "config has been manually modified" warning every upgrade. Fix: `--keep="<that file>"` (renamed files like `config.yml` don't collide).

## Backup must exclude rebuildable artifacts
Declaring the whole install_dir when it contains `node_modules`/build output/binary (~600MB+) makes restore extract them half-broken (`npm warn tar TAR_ENTRY_ERROR ENOENT`) and the post-restore/`change_url` rebuild crashes. Fix: `rm -rf` the artifacts at top of scripts/backup (before `ynh_backup` declares them) and rebuild in scripts/restore after `ynh_restore`.

## package_check CLI
`package_check.sh` has no test-filter flag (no `-F`); it runs the full tests.toml suite per DIST. "Global level: 0 (Broken)" in a local run just means catalog/GitHub-org checks couldn't run — read the 7-line Tests summary instead.
