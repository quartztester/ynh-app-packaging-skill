# Native runtimes and private sidecar services (no Docker)

Pattern proven packaging a Bun/Elysia server (cap) that upstream only ships as a Docker image: native runtime binary + private per-app redis, both under YunoHost resources.

- Upstream Dockerfile/compose = deployment spec, never runtime: map `RUN apt-get install` → `[resources] apt.packages`, build/run commands → `scripts/install` + systemd unit, sidecar containers → private dep instances (redis/postgres). Docker stays translation input only.

## Self-contained .NET apps (*arr family class; Prowlarr blind run 2026-12-03, Radarr transfer run 2026-12-04 one-shot green)
- Releases are per-arch tarballs (`linux-arm64`/`linux-x64`); verify arch string IN the asset name (Radarr re-tags `linux-arm64`→`arm64`). NO dotnet or libicu apt package — bundle ships its own runtime+ICU (ldd-verified). Inspect the tarball layout FIRST: older apps are a single-file native ELF; newer (Radarr v7+: apphost + ~440-dll self-contained dir). The single-file `DOTNET_BUNDLE_EXTRACT_BASE_DIR` trick below is DEAD CONFIG on a dir layout — harmless but don't premise on it.
- Single-file bundles extract the runtime at every start to `$TMPDIR/.net` — under systemd `PrivateTmp=yes` that re-extracts per start and can ENOSPC on small /tmp: set unit `Environment=DOTNET_BUNDLE_EXTRACT_BASE_DIR=<data_dir>/.dotnet-extract` (app-owned dir) instead of fighting PrivateTmp.
- Config-file apps that store their own API key in that file (all *arr: `config.xml <ApiKey>`): generate the key as a setting, render it IN, and use it for every loopback API call — `/api/v1/*` REQUIRES the key header even when app auth is `None`/disabled (missing key = 401 with EMPTY body, which a naive `curl -s` empty-string probe misreports as "service not answering").
- **UrlBase trap**: once `<UrlBase>/path</UrlBase>` is set, EVERY app endpoint including `/api/v1/` lives under the prefix; bare `http://127.0.0.1:$port/api/...` returns 307/401 and looks like total failure. Health probes and provisioning calls must be `http://127.0.0.1:$port$url_base/...` where `$url_base` mirrors the rendered config (`""` for path=/). Prove it in a scratch smoke (host-level run, set UrlBase, curl with/without prefix) before touching the unit.
- First-run admin provisioning without the wizard: `GET /api/v1/config/host` (with key) → mutate JSON (`.authenticationMethod="forms" | .username=... | .password=$pw | .passwordConfirmation=$pw`) → `PUT .../config/host/1` same key. This is the wizard's own route; the app live-applies AND persists it (no config re-render, no restart needed for auth to take effect).
- **App-owns-its-config rule** (package_check FAILs on it): the app normalizes/rewrites config.xml after first boot, so a `ynh_config_add` checksum is a guaranteed "file got manually modified" mismatch at every later render (upgrade/change_url post-check greps it). Correct pattern: minimal template (only BindAddress/Port/ApiKey/AuthenticationMethod/UrlBase — the app fills the rest), rendered ONCE before first start with a plain `cp ../conf/... + sed s|__VAR__|...|g` (helpers 2.1 has NO public render-without-checksum helper; `ynh_render_template` does not exist), never ynh_store_file_checksum it, never re-render on upgrade, re-render ONLY in change_url (UrlBase must follow), restore keeps the backed-up file. A one-line comment in _common.sh: app owns this file.
- **In-app updater pin (YunoHost owns updates)**: `UpdateMechanism=External` in config.xml gets reverted to `BuiltIn` by the app at every boot, and env vars are ignored. The durable pin is `package_info` `UpdateMethod=external` in config.xml — but the app only reads package_info when its startup dir is literally `bin`, i.e. run the app from `$install_dir/bin/` (install the payload there) for the pin to hold. Verify `update`/`updateMechanism` via API on the probe after a restart; the suite passes with the updater ENABLED (suite green ≠ requirement met).
- Backup class trap: declaring the data dir is fine, but NOTHING may (re)start the service between declaring and archiving — SQLite `-wal/-shm` sidecars churn and `tar` dies mid-scan `FileNotFoundError: <db>-shm` ("Could not create the backup archive"). The core stops registered services around backup; a backup script that runs its own `ynh_systemctl stop/start` (or `--wait_until` start at the end) breaks that. Backup script = print_info + ynh_backup list, nothing else.
- .NET 6+ and JVM seccomp: do NOT put `SystemCallFilter=@system-service` (or example_ynh's `~@clock…@privileged` deny-list baseline) in the unit until tested — .NET runtime probes make syscalls the preset blocks → `SIGSYS` crashloop. JVM: example_ynh hardening baseline's deny-list empirically killed the service on an arm64 bookworm box (probe-proven, jenkins 2026-12); ship the baseline only line-by-line-verified, and document any carve-out IN the unit as a comment. `NoNewPrivileges/PrivateTmp/ProtectSystem=full` are safe; test each hardening line separately. VERIFIED FORM (.NET on bookworm/systemd 252, prowlarr suite 8/8): deny-only `SystemCallFilter=~@clock @cpu-emulation @debug @keyring @mount @obsolete @raw-io @reboot @swap` + `SystemCallErrorNumber=EPERM`, NO allow-list — an allow-list systemd cannot fully resolve SIGSYS-kills the runtime at startup (prowlarr run-1). JVM counter-case: same deny-list kills Jenkins' JVM — carve-outs are per-runtime, empirically, never copy a 'safe' baseline across runtimes.
- systemd `--wait_until` works on the app's stdout line "Now listening on" (log to /var/log/$app via `StandardOutput=append:` per the STDOUT 209/append trap; log dir must exist app-owned before first start). Pass `--timeout=180`: default 60s is too tight for first-boot SQLite migrations under CI load (~45s measured on a loaded box).
- Transfer result: Radarr (same class, different upstream) reached suite 7/7 OK on its FIRST run with this section — one-suite-per-package achieved for the *arr class.

## Pinned runtime binary via resources.sources
- Official runtime releases (oven-sh/bun, nodejs) publish per-arch zips → per-arch source entries:
  ```toml
  [resources.sources.bun]
  format = "zip"
  amd64.url = ".../bun-linux-x64.zip"   # sha256 each
  arm64.url = ".../bun-linux-aarch64.zip"
  ```
  Zip has one `bun-linux-<arch>/` level → default `in_subdir = true` lands `bin/bun` clean. `chmod 755` after extract.
- Monorepo tarball for a subdir app (e.g. `standalone/`): DO NOT use `in_subdir = 2`. `ynh_setup_source` implements it as `tar --strip-components=2`, which flattens EVERY second-level dir into dest_dir — in the cap monorepo `docs/package.json` clobbered `standalone/package.json` and bun installed a bogus 19-pkg dev tree (app: `Cannot find module '@elysiajs/cors'`, install fails at the health probe). Correct pattern: `in_subdir = 1` extracting into a staging dir (`$install_dir/.repo`), then a `_common.sh` helper that `mv`s the wanted subdir's files over the previous ones (rm -rf src/ public/ + tarball-supplied files first; preserve node_modules, cache dir, bin/, env). No helper does strip-components for zip; single-level (in_subdir=true) is safe there.
- Keep runtime version + app version both recorded as app settings (`bun_version`, ...) so upgrade scripts can compare.
- **pnpm/npm monorepo module paths (umami iteration-7): resolve build-time deps by BARE require with cwd = build root, never a hardcoded `<subdir>/node_modules/<pkg>` path.** pnpm installs a package's deps where THAT package declares them: umami v3's `bcryptjs` sits in the ROOT `package.json`, so it materializes at `build/node_modules/bcryptjs` while `build/src/node_modules/bcryptjs` does not exist — a hardcoded src-relative require dies at install with `Cannot find module` even though a scratch smoke "proved" it (scratch layouts differ from the real build tree). `node -e` resolves bare specifiers from the process cwd, so inside the build pushd: `ynh_exec_as_app node -e 'console.log(require("bcryptjs").hashSync(process.argv[1], 10))' "$pw"`. Before hardcoding ANY module path, verify where the dep is declared: `grep '"<pkg>"' <build>/{package.json,*/package.json}` — declare-where-installs-where is the rule.

## Offline lockfile install as the app user
```bash
ynh_exec_as_app env HOME="$install_dir" \
  bash -c "cd '$install_dir' && '$install_dir/bin/bun' install --production --frozen-lockfile --cache-dir '$install_dir/.bun-cache'"
```
- The system user has NO writable home (`/var/www/$app` exists but set HOME explicitly — bun/node caches want `$HOME`).
- `--frozen-lockfile` = exact versions from bun.lock/package-lock; offline after first resolution when versions are already in the lockfile cache dir. Keep the cache dir in-tree (`.bun-cache`) and pass it via `--keep` on upgrade's `ynh_setup_source` so upgrades resolve from cache.
- `ynh_setup_source` without `--keep` wipes the dest dir (incl. node_modules) — always reinstall deps after setup_source in upgrade, and list runtime artifacts (`bin/`, dot-cache dirs) in `--keep`.

## Private per-app redis instance (recommended over shared DB numbers)
YunoHost's `ynh_redis_get_free_db` shares the system redis (flushdb risk, config drift, no per-app auth). For apps whose state is critical (keys, sessions), run a PRIVATE instance like upstream's compose does with a dedicated valkey container:
- Book a SECOND port: `[resources.ports] redis.default = <port>` → setting `$port_redis` (named ports expose as `port_<name>`; `main` → plain `$port`). Loopback-bound; never firewall-allowed.
- Own `redis.conf` template rendered into `$install_dir`: `port __REDIS_PORT__`, `bind 127.0.0.1 -::1`, `requirepass __REDIS_PASSWORD__` (generated, stored in settings, never printed), `dir $data_dir/redis`, `save 60 1`, `maxmemory 128mb`, `maxmemory-policy noeviction` (noeviction matters: eviction of `noeviction`-flagged auth/session keys silently breaks the app; upstream compose pins the same).
- Second systemd unit via `ynh_config_add_systemd --service="${app}-redis" --template=redis.service` (`Type=notify` is valid for Debian redis-server with `--supervised systemd`; `ReadWritePaths=$data_dir/redis` for the dump dir under ProtectSystem=full). Register both with `yunohost service add`.
- The app unit gets `After=`/`Requires=` on `${app}-redis.service`; stop/start order: app first down, redis second; start reverse.
- Backup: `redis-cli -h 127.0.0.1 -p $port_redis -a $redis_password --no-auth-warning bgsave` in the backup script, then the RDB rides along inside the already-declared `$data_dir` backup. Auth via env or `-a --no-auth-warning` only — the password must never hit logs.
- apt `redis-server` is then just the binary provider; remove scripts leave the package installed (shared system redis may use it).

## Pinned standalone CPython for modern Django/Python apps (linkding_ynh, 2026-10-26)
When the app needs a Python newer than Debian's (Django 6 wants ≥3.13; Debian 12 ships 3.11), pin [astral-sh/python-build-standalone](https://github.com/astral-sh/python-build-standalone) per-arch tar.gz as a `resources.sources` entry extracted to `$install_dir/python`, and pin `astral-sh/uv` the same way (`$install_dir/.uv-bin`) to sync deps from the app's committed lockfile (`uv sync --frozen --no-dev`) as the app user.
- **CC trap**: the standalone build's sysconfig hardcodes `CC = clang` (rarely installed) — export `CC=gcc` plus `LDFLAGS="-L$install_dir/python/lib -Wl,-rpath,$install_dir/python/lib"` for any C extension build (uwsgi), or uv dies with "you need a C compiler".
- **Relocated interpreter under uwsgi**: `--virtualenv` mangles PYTHONHOME for a relocated standalone interpreter. Instead set unit env `PYTHONHOME=$install_dir/python` + `PYTHONPATH=$install_dir/.venv/lib/python3.N/site-packages` and drop the flag.
- **uv cwd trap**: YunoHost runs scripts from a root-owned tmp dir; uv's config discovery walks UP from cwd and dies on EACCES. Always `cd '$install_dir'` (inside the `ynh_exec_as_app bash -c`) before invoking uv. Keep `.cache` in the setup_source `--keep` list so re-syncs stay fast.
- **Env-var FORMAT verification**: before templating any `LD_*`/`*_PATH` var, read the upstream settings module for how it composes URLs from it — linkding builds routes as `"/" + LD_CONTEXT_PATH + "route"`, so the correct value is `path/` (NO leading slash). A wrong format produces app-level 404s on every route that masquerade as nginx/permission bugs. Same discipline for Python-bool vars (`True`/`False` literal casing).
- Subpath apps: uwsgi static maps need the context prefix too (`static-map = /<context>static=static`); nginx `client_max_body_size 100m` if the app imports HTML files.
- SQLite apps: run `manage.py enable_wal` once (install) — concurrent web+worker access without WAL corrupts/collides; tasks DB (`migrate_tasks`) is separate.


## Redis URL forms worth knowing (Bun RedisClient, ioredis)
- `redis://:pass@host:port` and trailing `/N` DB selection both honored — but a private instance beats DB-index isolation on a shared server.
- Apps that `PING` at boot and crash on failure: install scripts must start the private redis BEFORE the app unit and health-loop on the app's combined `/health` (not just `/health/live`).

## Admin-key apps (no user system, single master key)
- Manifest `[install.admin_key] type = "password"` question; store in app settings so config panel/restore can re-render env. Help text must tell the user how to read it back (`yunohost app setting <app> admin_key`).
- Double-lock model: portal gates the key-management API prefixes; the app's own key guards its dashboard. Tell the user in install output + README which prefix is portal-gated.
- Rate-limit/IP awareness: behind nginx always set `proxy_set_header X-Forwarded-For $remote_addr` (overwrite, not append) for apps that trust XFF — client-forged chains get stripped; CF-fronted domains additionally get CF-Connecting-IP which most apps read first anyway.

## GUI-app containers (webtop/selkies family): probe before declaring infeasible
- For `linuxserver/docker-<app>`-style desktop images, read the Dockerfile via raw.githubusercontent and the file list via `api.github.com/repos/<repo>/git/trees/<branch>?recursive=1` FIRST: these repos often ship only the upstream AppImage/deb extracted to /opt plus launcher scripts — the real machinery lives in the base image (compositor + WebRTC/VNC browser streaming + s6), not in app-specific code.
- Consequence: the app is NOT docker-only — pin the upstream binary via `ynh_setup_source` (AppImage → `--appimage-extract` into `$install_dir`), apt-install the Electron GUI deps (`libgtk-3-0 libnss3 libatk-bridge2.0`). The packaging work is the streaming layer, not the app.
- Minimal native streaming stack, all stock Debian: xvfb + x11vnc + noVNC/websockify, nginx with websocket upgrade, ssowat in front (VNC password in app settings). Latency worse than WebRTC but fine for text apps; chasing GPU-parity WebRTC stacks (Selkies/KasmVNC) natively is not worth the fragility.
- Flag BEFORE investing: these containers expose ONE shared desktop session — YunoHost multi-user collapses into a single shared app instance/vault.

## Python apps upstream ships as Docker+Chrome images (flaresolverr_ynh)
- Upstream's release tarball can be a pyinstaller bundle with an amd64 Chrome baked in — read the Dockerfile first: if it's just `pip install` + apt chromium, package THAT natively (source archive + `python3 -m venv` + apt `chromium chromium-driver xvfb`) and get `architectures = "all"` for free where the binary bundle gives amd64-only.
- Docker-isms hardcoded in app code (`/app/chromedriver` detection) → `sed -i` the one literal to `$install_dir/...` in install AND upgrade (source re-extracts every upgrade). Never populate system `/app` — collides across multi-instance.
- Chromium-driven Python caches (undetected_chromedriver's patched binary) write under `$HOME`: set `Environment=HOME=__DATA_DIR__` in the unit, else it writes to root's home when run by systemd.
- app's pinned deps vs Debian python: check `requires_python` on PyPI for the pinned versions before committing to bookworm python (websockets 17 needs >=3.11 = bookworm exactly OK).
- Functionality test payload for FlareSolverr v3.5+: `{"cmd":"request.get","url":"...","method":"get"}` — flat, no `params` wrapper, cmd is dotted (`request`, or nested `params`, both return a parse-ish error that looks like a broken service).

- v2.1 has NO `ynh_exec_warn_less` (v1 helper, dies 'command not found' mid-upgrade): plain command + `-qq` flags, or `ynh_exec_and_print_stderr_only_if_error` / `ynh_hide_warnings` from helpers.v2.1.d/logging.

## Privileged / kernel-device class (wireguard_ynh blind run + stage-2 diff vs official, 2026-12-03)
Apps touching kernel modules/interfaces (tunnels, bridges, taps) need decisions the web-app playbook never asks:
- Probe module support at install: `ip link add dev <probe> type <kind> && ip link del <probe>` — fails cleanly on kernels without the module, long before a confusing service-start timeout.
- apt: ship `wireguard-tools`, NOT the `wireguard` metapackage — the metapackage pulls a `linux-image-*` metapackage and breaks container installs. Older-kernel fallback lives in apt itself: `[resources.apt] packages_from_raw_bash` echoing `wireguard-dkms linux-headers-$(uname -r)` behind a `dpkg --compare-versions $(uname -r) lt 5.6` guard (official wireguard_ynh pattern).
- systemd unit runs as root with sandboxing off ON PURPOSE — a class decision, not sloppiness: doc/DESIGN.md must say so explicitly, else the next maintainer "fixes" it and breaks the app.
- Host side effects (sysctl drop-in like `net.ipv4.ip_forward=1`): own them loudly — PRE_INSTALL says the machine gets forwarding, doc/ADMIN.md says who owns it and what remove does/does not reset (deleting your drop-in file is yours; reverting a runtime value you do not solely own is not).
- NAT/routing for tunnel clients goes through the YNH-managed nftables drop-in: `ynh_config_add --template=nftables.conf --destination="/etc/nftables.d/$app.conf"` + reload nftables, remove with `ynh_safe_rm` + reload, and include the reload in restore. Do NOT shell out to iptables.
- `yunohost service add --needs_exposed_ports` shows red in diagnosis for UDP even behind correct forwarding — a known diagnosis blind spot; note it in doc/DESIGN.md instead of "fixing" the port.
