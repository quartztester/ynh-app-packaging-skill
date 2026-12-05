#!/usr/bin/env python3
import json, os
S = json.load(open("/root/workspace/blast-radius-eval/dataset2.json"))
out = "/root/workspace/blast-radius-eval/scenarios2"; os.makedirs(out, exist_ok=True)
for f in os.listdir(out): os.remove(os.path.join(out, f))
def block(s):
    fc = s["facts"]
    return f"""### REPO {s['repo']} (issue #{s['issue']}: {s['title'][:100]})
Issue excerpt: {s['body'][:520]}
scripts/upgrade (excerpt):
{s['upgrade_script'][:1800]}
systemd unit (excerpt): {s['systemd_excerpt'][:700]}
Packaging facts: --keep list: [{', '.join(fc['keep']) or 'none'}] | upgrade uses --full_replace: {fc['full_replace']} | package declares [resources.data_dir]: {fc['data_dir']}"""
blocks = [block(s) for s in S]
for i in range(0, len(S), 4):
    open(f"{out}/chunk_{i//4}.md", "w").write("\n\n".join(blocks[i:i+4]))
print("wrote", (len(S)+3)//4, "chunks")
