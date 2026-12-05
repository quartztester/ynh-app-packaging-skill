import os
#!/usr/bin/env python3
"""Build self-contained scenario chunk files for the blast-radius A/B eval."""
EVAL_DIR = os.environ.get("BLAST_EVAL_DIR", "blast-radius-eval")

S = json.load(open(EVAL_DIR + "//dataset.json"))[:40]
out_dir = EVAL_DIR + "//scenarios"
import os; os.makedirs(out_dir, exist_ok=True)

def block(s):
    sig = s["signals"]
    keep = ",".join(sig["keep"]) or "none"
    return f"""### REPO {s['repo']} (issue #{s['issue']}: {s['title'][:100]})
Issue excerpt: {s['body'][:500]}
scripts/upgrade (excerpt):
{s['upgrade_script'][:1600]}
systemd unit (excerpt): {s['systemd_excerpt'][:600]}
Packaging facts: --keep list: [{keep}] | upgrade uses --full_replace: {sig['uses_full_replace']} | package declares [resources.data_dir]: {sig['data_dir_resource']}"""

# only scenarios with an upgrade script worth fixing
blocks = [block(s) for s in S]
for i in range(0, 40, 4):
    chunk = blocks[i:i+4]
    open(f"{out_dir}/chunk_{i//4}.md", "w").write("\n\n".join(chunk))
print("wrote", len(os.listdir(out_dir)), "chunks of 4 scenarios")
