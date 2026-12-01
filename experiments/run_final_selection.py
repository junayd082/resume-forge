"""Experiment 2: local search for versions that prove EVERY requirement, then render the chosen resume
and run the real PDF parse check. Writes results/final_selection.json and a sample PDF."""
import json, itertools, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from resume_forge.variant_search import build, score
from resume_forge.render import build_docx, to_pdf, parse_check

base = dict(selection="coverage", j2_bullets=3, intern=False, skills_order="jd", skills_first=True, stuffing=False)
space = dict(phrasing=["mirror", "best", "impact"], j1_bullets=[7, 8, 9], summary=["targeted", "targeted2", "tribunal"],
             headline=["generic", "targeted"], projects=[0, 1], order=["coverage", "priority"])
res = []
for vals in itertools.product(*space.values()):
    cfg = {**base, **dict(zip(space, vals))}; s = score(build(cfg))
    res.append({"cfg": cfg, "full": sum(v >= 1.0 for v in s["per"].values()), "of": len(s["per"]),
                "total": s["total"], "grade": s["grade"], "lines": s["lines"]})
res.sort(key=lambda x: (-x["full"], -x["total"]))
# Final pick used in the project write-up (mirror phrasing + tribunal summary + priority order)
chosen = dict(base, phrasing="mirror", j1_bullets=9, summary="tribunal", headline="generic", projects=1, order="priority")
r = build(chosen); s = score(r)
out = Path("results/samples"); out.mkdir(parents=True, exist_ok=True)
p = out / "Maya_Okafor_Senior_Data_Analyst.docx"; build_docx(r, str(p)); pdf = to_pdf(str(p), str(out))
chk, _ = parse_check(pdf, r)
report = {"candidates_tried": len(res), "with_all_requirements_proven": sum(x["full"] == x["of"] for x in res),
          "top5": res[:5], "chosen_cfg": chosen, "chosen_grade": s["grade"],
          "chosen_requirements_fully_proven": f'{sum(v >= 1.0 for v in s["per"].values())}/{len(s["per"])}', "parse_check": chk}
json.dump(report, open("results/final_selection.json", "w"), indent=1)
print(json.dumps({k: report[k] for k in ["candidates_tried", "with_all_requirements_proven", "chosen_grade", "chosen_requirements_fully_proven", "parse_check"]}, indent=1))
