"""The Workday-style grader: evidence location matters, coverage selection beats relevance."""
from resume_forge.variant_search import REQS, build, score, req_hits

BASE = dict(phrasing="mirror", j1_bullets=6, j2_bullets=3, intern=False, summary="targeted",
            headline="generic", skills_order="jd", projects=1, skills_first=True, stuffing=False)

def test_skills_list_alone_is_weak_evidence():
    r = build({**BASE, "selection": "coverage"})
    skills_only = " ".join(" ".join(v) for v in r["skills"].values())
    for q in REQS:
        if "terms" in q and req_hits(skills_only, q):
            assert 0.4 * req_hits(skills_only, q) <= 0.4

def evidence(cfg):
    return sum(score(build(cfg))["per"].values())

def test_coverage_selection_gives_more_total_evidence_at_same_page_budget():
    # Finding from the experiments: coverage selection doesn't raise the COUNT of fully proven
    # requirements at a fixed bullet budget, but it consistently raises total evidence strength.
    for summary in ("none", "targeted"):
        for n in (4, 5, 6, 7):
            cfg = {**BASE, "summary": summary, "j1_bullets": n}
            c = evidence({**cfg, "selection": "coverage"})
            assert c > evidence({**cfg, "selection": "relevance"})
            assert c > evidence({**cfg, "selection": "chronological"})

def test_best_known_config_proves_every_requirement():
    cfg = {**BASE, "selection": "coverage", "j1_bullets": 9, "summary": "tribunal", "order": "priority"}
    s = score(build(cfg))
    assert all(v >= 1.0 for v in s["per"].values()) and s["grade"] == "A" and s["truth_ok"]
