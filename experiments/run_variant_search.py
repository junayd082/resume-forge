"""Experiment 1: score every combination of resume strategies for the fictional 'Maya' candidate.
Writes the top 200, per-setting importance and a run summary to results/variant_search/."""
import csv, json, time, statistics as st, collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from resume_forge.variant_search import KNOBS, all_configs, build, score

OUT = Path("results/variant_search"); OUT.mkdir(parents=True, exist_ok=True)
t = time.time(); rows = []
for cfg in all_configs():
    s = score(build(cfg))
    rows.append({**cfg, **{k: v for k, v in s.items() if k not in ("per", "irrelevant")},
                 "full_reqs": sum(v >= 1.0 for v in s["per"].values())})
rows.sort(key=lambda r: -r["total"])
with open(OUT / "leaderboard_top200.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows[:200])
with open(OUT / "knob_importance.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["setting", "value", "mean_score", "spread_for_setting"])
    for k, vals in KNOBS.items():
        m = {str(v): st.mean(r["total"] for r in rows if r[k] == v) for v in vals}
        spread = max(m.values()) - min(m.values())
        for v, x in m.items(): w.writerow([k, v, round(x, 4), round(spread, 4)])
stuffed = next(i for i, r in enumerate(rows) if r["stuffing"])
summary = {"variants_scored": len(rows), "seconds": round(time.time() - t, 1),
           "grade_counts": dict(collections.Counter(r["grade"] for r in rows)),
           "best_total": rows[0]["total"], "top200_spread": round(rows[0]["total"] - rows[199]["total"], 4),
           "best_keyword_stuffed_rank": stuffed + 1, "truth_violations_in_top200": sum(not r["truth_ok"] for r in rows[:200])}
json.dump(summary, open(OUT / "summary.json", "w"), indent=1); print(json.dumps(summary, indent=1))
