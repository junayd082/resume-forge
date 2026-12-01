"""The core promise: nothing on a resume that is not in the candidate's verified vault."""
import itertools
from conftest import load_fixture
from resume_forge.variant_search import VAULT, KNOBS, build, score

ALL_PHRASINGS = {v for f in VAULT["facts"] + VAULT["projects"] for v in f["v"].values()}
VAULT_SKILLS = {s for v in VAULT["skills"].values() for s in v}

def sample_configs(n=300):
    return itertools.islice(({**dict(zip(KNOBS, vals))} for vals in itertools.product(*KNOBS.values())), 0, None, 55296 // n)

def test_every_bullet_comes_from_the_vault():
    for cfg in sample_configs():
        r = build(cfg)
        for j in r["experience"]:
            for b in j["bullets"]:
                assert b in ALL_PHRASINGS, b
        for p in r["projects"]:
            assert p["bullet"] in ALL_PHRASINGS

def test_skills_never_invented_unless_stuffing_is_on():
    for cfg in sample_configs():
        if cfg["stuffing"]: continue
        r = build(cfg)
        assert {s for v in r["skills"].values() for s in v} <= VAULT_SKILLS

def test_keyword_stuffing_fails_the_truth_check():
    cfg = dict(phrasing="mirror", selection="coverage", j1_bullets=8, j2_bullets=3, intern=False, summary="targeted2",
               headline="targeted", skills_order="jd", projects=1, skills_first=True, stuffing=True)
    s = score(build(cfg)); clean = score(build({**cfg, "stuffing": False}))
    assert not s["truth_ok"] and clean["truth_ok"]
    assert s["total"] < clean["total"] - 0.5

def test_interview_built_resumes_only_use_sourced_facts():
    for name, bullets_of in [("vikram", lambda m: m.resume["experience"]), ("priya", lambda m: m.r["experience"])]:
        m = load_fixture(name)
        facts = set((m.FACTS.values() if name == "vikram" else m.B.values()))
        facts = {f[1] if isinstance(f, tuple) else f for f in facts}
        for job in bullets_of(m):
            for b in job["bullets"]:
                assert b in facts, f"{name}: untraceable bullet: {b}"
    vik = load_fixture("vikram")
    assert all(src for src, _ in vik.FACTS.values()), "every Vikram fact must cite the interview answer it came from"
