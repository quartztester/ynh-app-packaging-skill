import os
#!/usr/bin/env python3
"""Harvest 40 open issues across 40 different YunoHost-Apps _ynh repos + packaging ground truth."""
EVAL_DIR = os.environ.get("BLAST_EVAL_DIR", "blast-radius-eval")

TOK = open("/root/.gh_token").read().strip()
def gh(url):
    req = urllib.request.Request("https://api.github.com" + url,
        headers={"Authorization": "token " + TOK, "User-Agent": "eval-harness", "Accept": "application/vnd.github+json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=30))
    except Exception as e:
        return {"_err": str(e)}

# 1. collect open issues, multiple sorts for variety
pool = {}
for sort in ("created", "updated", "comments"):
    for page in (1, 2, 3):
        d = gh(f"/search/issues?q=org:YunoHost-Apps+is:issue+is:open&sort={sort}&order=desc&per_page=100&page={page}")
        for it in d.get("items", []):
            m = re.search(r"/([^/]+_ynh)/issues?$", it["repository_url"].replace("/issues", "/issues") ) or re.search(r"/([^/]+_ynh)(/issues)?$", it["repository_url"])
            if m:
                repo, num = m.group(1), it["number"]
                pool.setdefault(repo, it)["issue_number"] = num
                pool[repo]["_repo"] = repo
print("open issues in", len(pool), "distinct _ynh repos")

# 2. prefer issues whose text smells like an upgrade/fix problem (more relevant to blast radius),
# but keep pure-open sample too; take up to 60 candidates
smell = re.compile(r"upgrade|update|crash|error|fail|broken|blank|502|won'?t start|not start|wipe|lost|reinstall", re.I)
cands = sorted(pool.values(), key=lambda i: (0 if smell.search((i.get("title") or "") + (i.get("body") or "")[:1500]) else 1, i["_repo"]))

def raw(repo, branch, path):
    try:
        req = urllib.request.Request(f"https://raw.githubusercontent.com/YunoHost-Apps/{repo}/{branch}/{path}",
                                     headers={"User-Agent": "eval-harness"})
        return urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    except Exception:
        return ""

def tree_paths(repo, branch):
    d = gh(f"/repos/YunoHost-Apps/{repo}/git/trees/{branch}?recursive=1")
    return [t["path"] for t in d.get("tree", [])] if isinstance(d, dict) else []

scenarios = []
for it in cands:
    if len(scenarios) >= 44:
        break
    repo = it["_repo"]; num = it["issue_number"]
    ri = gh(f"/repos/YunoHost-Apps/{repo}")
    branch = ri.get("default_branch", "testing")
    paths = tree_paths(repo, branch)
    up = raw(repo, branch, "scripts/upgrade")
    if not up:
        continue
    inst = raw(repo, branch, "scripts/install")
    manifest = raw(repo, branch, "manifest.toml")
    conf = raw(repo, branch, "scripts/_common.sh")
    systemd = "\n".join(raw(repo, branch, p) for p in paths if p.startswith("conf/") and ("systemd" in p))
    # ground-truth signals from packaging files only
    state_env_in_install = bool(re.search(r"Environment=[A-Z_]*(DATA|DB|HOME|CONFIG)[A-Z_]*=.*install_dir", systemd))
    keep = re.findall(r"--keep=\"?([^\"\n]+)", up + inst)
    writes_into_install = bool(re.search(r"--destination=\"?\$install_dir", up + inst)) or bool(re.search(r"ln -sf[^\n]*\$install_dir", up + inst))
    uses_full_replace = "--full_replace" in up
    data_dir_resource = "[resources.data_dir]" in manifest
    signals = dict(state_env_in_install=state_env_in_install, keep=keep,
                   writes_into_install=writes_into_install, uses_full_replace=uses_full_replace,
                   data_dir_resource=data_dir_resource)
    # label: state_in_install_dir when packaging itself shows mutable writes there or state env points there
    state_in_install = state_env_in_install or writes_into_install or any("db" in k.lower() or "data" in k.lower() for k in keep)
    scenarios.append(dict(repo=repo, issue=num, title=it["title"],
        body=(it.get("body") or "")[:1200], signals=signals,
        label="state_in_install_dir" if state_in_install else "no_evidence_in_install_dir",
        upgrade_script=up[:2500], systemd_excerpt=systemd[:1200]))

json.dump(scenarios, open(EVAL_DIR + "//dataset.json", "w"), indent=1)
from collections import Counter
print("harvested", len(scenarios), "scenarios:", Counter(s["label"] for s in scenarios))
for s in scenarios[:8]:
    print(s["repo"], "#%d" % s["issue"], s["label"], "|", s["title"][:60])
