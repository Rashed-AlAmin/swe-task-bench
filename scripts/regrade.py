#!/usr/bin/env python3
"""regrade.py <PR#>... — re-grade recorded candidate diffs against the CURRENT
tasks/click-<PR>/{test.patch,task.json}. No model calls: each saved diff is
re-applied to a clean worktree at the base commit and graded by grade.py.
Writes the new verdict fields into the result JSON and keeps the previous one
under "previous_verdict"."""
import glob, json, os, shutil, subprocess as sp, sys
ROOT = os.path.expanduser("~/Desktop/swe-task-bench"); REPO = f"{ROOT}/repo"
VENV = f"{ROOT}/.venv/bin/python"
KEYS = ["resolved","f2p_passed","f2p_total","p2p_broken","p2p_total","p2p_broken_ids"]
def sh(c, cwd=None): return sp.run(c, cwd=cwd, capture_output=True, text=True)
for pr in sys.argv[1:]:
    T = f"{ROOT}/tasks/click-{pr}"; base = json.load(open(f"{T}/task.json"))["base_commit"]
    for jf in sorted(glob.glob(f"{ROOT}/results/click-{pr}__*.json")):
        rec = json.load(open(jf)); df = jf[:-5] + ".diff"; wt = f"{ROOT}/work/regrade-{pr}"
        sh(["git","worktree","remove","--force",wt], REPO); shutil.rmtree(wt, ignore_errors=True)
        sh(["git","worktree","add","--detach",wt,base], REPO)
        if os.path.getsize(df):
            a = sh(["git","apply","--exclude=tests/*",df], wt)
            if a.returncode: print(os.path.basename(jf), "DIFF DID NOT APPLY", a.stderr[-200:]); continue
        v = json.loads(sh([VENV, f"{ROOT}/scripts/grade.py", wt, T]).stdout)
        old = {k: rec.get(k) for k in KEYS}
        if old["resolved"] != v["resolved"] or old["f2p_passed"] != v["f2p_passed"] or old["p2p_broken"] != v["p2p_broken"]:
            rec["previous_verdict"] = old; rec.update({k: v[k] for k in KEYS})
        print(f"{os.path.basename(jf)[:-5]:55} {old['resolved']!s:5} -> {v['resolved']!s:5} p2p_broken {old['p2p_broken']}->{v['p2p_broken']} {v['p2p_broken_ids'][:2]}")
        json.dump(rec, open(jf,"w"), indent=2)
        sh(["git","worktree","remove","--force",wt], REPO)
