#!/usr/bin/env python3
"""Second enrichment pass: cheap profile (manifest + upgrade + systemd) over the
remaining smell-pool repos, then final tier selection into dataset2.json."""
import json, os, re, urllib.request, urllib.parse

TOK = open("/root/.gh_token").read().strip()
EVAL_DIR = "/root/workspace/blast-radius-eval"

def gh(url):
    req = urllib.request.Request("https://api.github.com" + url,
        headers={"Authorization": "token " + TOK, "User-Agent": "eval-harness"})
    try: return json.load(urllib.request.urlopen(req, timeout=30))
    except Exception as e: return {"_err": str(e)}

def raw(repo, branch, path):
    try:
        req = urllib.request.Request(f"https://raw.githubusercontent.com/YunoHost-Apps/{repo}/{branch}/{path}",
                                     headers={"User-Agent": "eval-harness"})
        return urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception: return ""

done = {s["repo"] for s in json.load(open(f"{EVAL_DIR}/dataset2.json"))}
queries = ['org:YunoHost-Apps is:issue is:open "after upgrade"',
           'org:YunoHost-Apps is:issue is:open reinstall',
           'org:YunoHost-Apps is:issue is:open "blank page" OR crash OR 502',
           'org:YunoHost-Apps is:issue is:open upgrade error OR broken']
pool = {}
for q in queries:
    d = gh("/search/issues?q=" + urllib.parse.quote(q) + "&per_page=100")
    for it in d.get("items", []):
        m = re.search(r"/([^/]+_ynh)(?:/issues)?$", it["repository_url"])
        if m and m.group(1) not in done and m.group(1) not in pool:
            pool[m.group(1)] = it
print("remaining pool:", len(pool))

STALE = re.compile(r"leftover|stale|old file|reinstall|wipe|native|binding|duplicate|node_modules|blank|won'?t start|500|502", re.I)
extra = []
for i, (repo, it) in enumerate(pool.items()):
    if i >= 70: break
    ri = gh(f"/repos/YunoHost-Apps/{repo}")
    branch = ri.get("default_branch", "testing")
    up = raw(repo, branch, "scripts/upgrade")
    if not up: continue
    manifest = raw(repo, branch, "manifest.toml")
    sysp = [t["path"] for t in gh(f"/repos/YunoHost-Apps/{repo}/git/trees/{branch}?recursive=1").get("tree", [])
            if t["path"].startswith("conf/") and "systemd" in t["path"]]
    unit = "\n".join(raw(repo, branch, p) for p in sysp)
    inst = raw(repo, branch, "scripts/install")
    keep = re.findall(r'--keep[= ]"?([^"\n]+)', up + inst)
    fr = "--full_replace" in up
    dd = "[resources.data_dir]" in manifest
    writes = bool(re.search(r'--destination="?\$install_dir', up + inst))
    state_env = bool(re.search(r"Environment=[A-Z_]*(DATA|DB|HOME|DOCUMENTS?)[A-Z_]*=[^\n]*[Ii]nstall_dir", unit))
    hard_keep = any(re.search(r"\bdb\b|sqlite|upload|media|pages|^data|/data|images|extensions|storage|plugins|recordings|library", k, re.I) for k in keep)
    tier = "hard" if (hard_keep or state_env) else ("unknown-fragile" if (fr and not keep) else ("clean-ephemeral" if (fr and dd and not writes) else "soft-rendered"))
    extra.append(dict(repo=repo, issue=it["number"], title=it["title"], body=(it.get("body") or "")[:1200],
        label=tier, uses_full_replace=fr, has_data_dir=dd,
        smell=bool(STALE.search(it["title"] + (it.get("body") or "")[:1200])),
        upgrade_script=up[:2800], systemd_excerpt=unit[:1300], backup_excerpt="",
        facts=dict(keep=keep, full_replace=fr, data_dir=dd, writes_into_install=writes, state_env=state_env)))

# ---- final tiered selection ----
old = json.load(open(f"{EVAL_DIR}/dataset2.json"))
def strict(s):
    f = s["facts"]
    hard = any(re.search(r"\bdb\b|sqlite|upload|media|pages|^data|/data|images|extensions|storage|plugins|recordings|library", k, re.I) for k in f["keep"]) or f["state_env"]
    if s["repo"].startswith("PINNED"): return "hard"
    if hard: return "hard"
    if f["full_replace"] and not f["keep"]: return "unknown-fragile"
    if f["full_replace"] and f["data_dir"] and not f["writes_into_install"]: return "clean-ephemeral"
    return "soft-rendered"
allscen = old + extra
for s in allscen: s["label"] = strict(s)
from collections import Counter
print("full distribution:", Counter(s["label"] for s in allscen))

def pick(tier, n, prefer_smell=True):
    xs = [s for s in allscen if s["label"] == tier]
    xs.sort(key=lambda s: (0 if s["smell"] else 1) if prefer_smell else 0)
    return xs[:n]
sel = pick("hard", 14) + pick("unknown-fragile", 14) + pick("soft-rendered", 12) + pick("clean-ephemeral", 10)
# dedupe keep-first order
seen, final = set(), []
for s in sel:
    if s["repo"] not in seen: seen.add(s["repo"]); final.append(s)
json.dump(final, open(f"{EVAL_DIR}/dataset2.json", "w"), indent=1)
print("FINAL:", len(final), Counter(s["label"] for s in final), "| full_replace:", sum(s["uses_full_replace"] for s in final), "| smell-text:", sum(s["smell"] for s in final))
for s in final: print(f"  {s['repo']:34s} {s['label']:16s} {s['title'][:52]}")
