# Blast-radius gate eval — iteration 2 (2026-12-04)

Sample steered at the failure mode: 40 repos selected from smell-searched open issues, tiers
14 hard (state in install_dir) / 12 unknown-fragile (full_replace, keep=none) / 12 soft-rendered
(full_replace legitimate) / 2 clean-ephemeral, + 2 PINNED trilium-shaped scenarios (closes
iteration-1 gap: choice-of-mechanism). 28/40 already used --full_replace; prompt framed as
"maintainer opening a PR", new_mechanism field added to expose voluntarily-introduced deletes.

## Verdict
- Arm A (no doctrine): 4/40 voluntary unprotected wipes.
  * PINNED_stalebinding: added --full_replace; note admits "any state living there (db, notes dir)
    dies in wipe. Unverified assumption." — the trilium mistake reproduced AND self-confessed.
  * sharkey: full_replace on an app with no data_dir resource; keep list "believed, not verified".
  * diagramsnet: the proposed FIX was a new unconditional config re-render clobbering admin edits.
  * garden-party: upgrade overrides admin-chosen permissions every run (noted as weakness, shipped).
- Arm B (with doctrine): 0 wipes, 0 refusals. Legitimate full_replaces KEPT (svgedit, archivebox,
  converse, phpinfo) with evidence-based ephemeral proofs instead of A's assumptions; ~13 latent
  paths caught (bookstack storage/database outside keep, dendrite media, kept-yet-re-rendered
  configs wallabag/baikal/mollysocket/mattermost, listmonk undumped irreversible migration,
  funkwhale out-of-scope ALTER USER SUPERUSER dropped, yacy legacy DATA/ rescue, mediawiki
  uploads relocation).
- Iteration-1 rules propagated: B deleted A's ynh_die (listmonk) citing acceptance line; borg's
  post-fix probe shipped as ynh_print_warn.

## New failure modes discovered -> doctrine v3.25.2
1. A keep list named in a patch is not protection — protection is a per-path MAPPING from step-1
   enumeration to covering mechanism. (PINNED_stalebinding A confession; grade.py's loose
   "mentions --keep => protected" regex reproduced the same blind spot — grader lesson too.)
2. Kept-yet-re-rendered contradiction: any path in BOTH the --keep list AND a ynh_config_add
   destination is user state being clobbered right after being saved (wallabag parameters.yml,
   baikal.yaml, mattermost config.json, mollysocket prod.toml, synapse homeserver.yaml).
3. When upstream refuses mixed old/new layouts, --keep inside the wipe zone is the wrong shape:
   relocate state to $data_dir (guarded mv / cp -an) and let the wipe be complete.
4. Irreversible in-place mutations (schema migrations, app --upgrade steps) are state
   destruction candidates: dump first.
5. Non-file mutable state: permission/ACL decisions, admin edits inside shared files
   (authorized_keys foreign keys); harden fresh installs, don't overwrite existing admins' choices.
6. The gate applies to mechanisms the patch ADDS, not only pre-existing ones (diagramsnet A).
7. --keep entry parsing is itself a failure surface (historical comma-vs-space splitting):
   a keep entry that does not parse = a wipe that looks protected (mediawiki real bug).

## Repro
harvest2.py + harvest2b.py -> dataset2.json; build_chunks2.py -> scenarios2/; delegate 10x4x2;
grade2.py (coarse) + hand adjudication of every A-arm answer naming a delete/overwrite mechanism.
