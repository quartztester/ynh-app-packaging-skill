
## 3.15.0 (Radarr transfer-run corrections)
- .NET: inspect tarball layout first (v7+ = apphost+dll dir, not single-file; EXTRACT_BASE_DIR dead there); updater pin = package_info UpdateMethod=external, only read when payload lives in $install_dir/bin; wait_until --timeout=180 for first-boot migrations.
- Traps: redaction truncates plain sha256 hex too (verified:true lies; verify digests by length/equality); `app change-url` hyphen; no `-F` on backup create/change-url.
- Eval: Radarr suite 7/7 one-shot — *arr class transfer proven.
