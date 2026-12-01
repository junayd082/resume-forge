"""Resume Forge variant search: generate resume variants from a vault, score them against a JD."""
import json, re, itertools, os
from pathlib import Path
from datetime import date
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_DIR = Path(os.environ.get("RF_DATA", Path(__file__).resolve().parent.parent / "fixtures" / "maya"))
VAULT = json.load(open(DATA_DIR / "vault.json"))
JD = json.load(open(DATA_DIR / "jd.json"))
REQS = JD["requirements"]

# ---------- helpers ----------
def ym(s):
    if s == "present": return date(2026, 11, 1)
    y, m = s.split("-"); return date(int(y), int(m), 1)

def fmt_date(s):
    return "Present" if s == "present" else ym(s).strftime("%b %Y")

def years_experience(job_ids):
    months = 0
    for j in VAULT["jobs"]:
        if j["id"] in job_ids and "Intern" not in j["title"]:
            a, b = ym(j["start"]), ym(j["end"])
            months += (b.year - a.year) * 12 + b.month - a.month + 1
    return months / 12

def has(text, terms):
    t = text.lower()
    return any(term in t for term in terms)

def req_hits(text, r):
    """0..1 evidence strength of a requirement inside a piece of text."""
    if "terms" not in r: return 0
    if not has(text, r["terms"]): return 0
    return 1.0 if (not r["depth_terms"] or has(text, r["depth_terms"])) else 0.7

def fact_relevance(text):
    w = {"required": 1.0, "preferred": 0.6, "responsibility": 0.8}
    return sum(w[r["type"]] * req_hits(text, r) for r in REQS) + (0.3 if re.search(r"\d", text) else 0)

# ---------- generator ----------
KNOBS = {
    "phrasing": ["plain", "impact", "mirror", "best"],
    "selection": ["chronological", "relevance", "coverage"],
    "j1_bullets": [5, 6, 7, 8],
    "j2_bullets": [2, 3],
    "intern": [True, False],
    "summary": ["none", "generic", "targeted", "targeted2"],
    "headline": ["none", "generic", "targeted"],
    "skills_order": ["vault", "jd"],
    "projects": [0, 1, 2],
    "skills_first": [True, False],
    "stuffing": [False, True],
}

def pick_phrase(f, mode):
    if mode != "best": return f["v"][mode]
    return max(f["v"].values(), key=lambda s: (fact_relevance(s), -abs(len(s.split()) - 24)))

def build(cfg):
    jobs = [j for j in VAULT["jobs"] if cfg["intern"] or "Intern" not in j["title"]]
    limits = {"J1": cfg["j1_bullets"], "J2": cfg["j2_bullets"], "J3": 1}
    exp = []
    covered = {q["id"]: 0.0 for q in REQS}
    for j in jobs:
        facts = [f for f in VAULT["facts"] if f["job"] == j["id"]]
        if cfg["selection"] == "relevance":
            facts = sorted(facts, key=lambda f: -fact_relevance(pick_phrase(f, "mirror")))
        elif cfg["selection"] == "coverage":
            chosen, pool = [], list(facts)
            while pool and len(chosen) < limits[j["id"]]:
                def gain(f):
                    t = pick_phrase(f, cfg["phrasing"] if cfg["phrasing"] != "plain" else "plain")
                    w = {"required": 1.0, "preferred": 0.6, "responsibility": 0.8}
                    return sum(w[q["type"]] * max(0, req_hits(t, q) - covered[q["id"]]) for q in REQS) + (0.15 if re.search(r"\d", t) else 0)
                best = max(pool, key=gain); pool.remove(best); chosen.append(best)
                t = pick_phrase(best, cfg["phrasing"])
                for q in REQS: covered[q["id"]] = max(covered[q["id"]], req_hits(t, q))
            facts = chosen + pool
        sel = facts[:limits[j["id"]]]
        if cfg.get("order") == "priority":   # required-qualification evidence first, then preferred
            def prio(f):
                t = pick_phrase(f, cfg["phrasing"])
                return -(sum(req_hits(t, q) for q in REQS if q["type"] in ("required", "responsibility")) * 2
                         + sum(req_hits(t, q) for q in REQS if q["type"] == "preferred"))
            sel = sorted(sel, key=prio)
        facts = sel + facts[len(sel):]
        exp.append({**j, "bullets": [pick_phrase(f, cfg["phrasing"]) for f in facts[:limits[j["id"]]]],
                    "fact_ids": [f["id"] for f in facts[:limits[j["id"]]]]})
    projs = sorted(VAULT["projects"], key=lambda p: -fact_relevance(p["v"]["mirror"]))[:cfg["projects"]]
    projs = [{"name": p["name"], "stack": p["stack"], "bullet": pick_phrase(p, cfg["phrasing"])} for p in projs]

    yrs = int(years_experience([j["id"] for j in jobs]))
    headline = {"none": "",
                "generic": "Data Analyst",
                "targeted": "Data Analyst | Healthcare Claims & Member Analytics | SQL, Python, Tableau"}[cfg["headline"]]
    summary = {"none": "",
               "generic": f"Data analyst with {yrs}+ years of experience turning data into insights. Skilled in SQL, Python and dashboards, with strong communication skills.",
               "targeted": f"Data analyst with {yrs}+ years of experience, including 4+ years in health insurance analytics on claims, enrollment and member engagement data. "
                           "Builds SQL data models in Snowflake and dbt, Tableau dashboards for leadership, and A/B tests and churn models that guide member retention and care management.",
               "targeted2": f"Data analyst with {yrs}+ years of experience, 4+ in health insurance analytics on claims, enrollment and member data. "
                            "Writes advanced SQL (window functions, CTEs) in Snowflake and dbt, automates pipelines in Python and Airflow, "
                            "and runs A/B tests and churn models for member retention. Presents findings to clinical, product and finance leaders.",
               "tribunal": f"Data analyst with {yrs}+ years of professional analytics experience, 4+ in health insurance analytics on claims and enrollment data and member outreach and retention programs. "
                           "Builds SQL data models in Snowflake and dbt, optimizes SQL with window functions and CTEs, automates Python and Airflow pipelines, and designs Tableau dashboards for leadership. "
                           "Runs A/B tests and churn models that guide member retention, and presents findings to clinical, product and finance leaders."}[cfg["summary"]]

    skills = {k: list(v) for k, v in VAULT["skills"].items()}
    if cfg["skills_order"] == "jd":
        order = ["SQL & Data", "Python & Stats", "BI & Reporting", "Domain"]
        skills = {k: skills[k] for k in order}  # drops irrelevant 'Other'
    if cfg["stuffing"]:
        skills["Keywords"] = [t for t in JD["core_terms"]] + ["care management", "KPI", "data quality", "retention"]

    return {"cfg": cfg, "contact": VAULT["contact"], "headline": headline, "summary": summary,
            "skills": skills, "experience": exp, "projects": projs,
            "education": VAULT["education"], "certs": VAULT["certifications"], "years": yrs}

# ---------- text rendering (same order as the docx) ----------
def to_text(r):
    c = r["contact"]
    parts = [c["name"], " | ".join([c["city"], c["phone"], c["email"], c["linkedin"]])]
    if r["headline"]: parts.append(r["headline"])
    if r["summary"]: parts += ["SUMMARY", r["summary"]]
    skills_block = ["SKILLS"] + [f"{k}: {', '.join(v)}" for k, v in r["skills"].items()]
    exp_block = ["EXPERIENCE"]
    for j in r["experience"]:
        exp_block.append(f"{j['title']}, {j['company']}, {j['location']}  {fmt_date(j['start'])} – {fmt_date(j['end'])}")
        exp_block += ["• " + b for b in j["bullets"]]
    parts += (skills_block + exp_block) if r["cfg"]["skills_first"] else (exp_block + skills_block)
    if r["projects"]:
        parts.append("PROJECTS")
        for p in r["projects"]:
            parts += [f"{p['name']} | {p['stack']}", "• " + p["bullet"]]
    parts.append("EDUCATION")
    for e in r["education"]:
        parts.append(f"{e['degree']}, {e['school']}, {e['location']}  {fmt_date(e['end'])}  GPA {e['gpa']}")
    parts += ["CERTIFICATIONS", "; ".join(r["certs"])]
    return "\n".join(parts)

def est_lines(text, cpl=112):
    return sum(max(1, -(-len(line) // cpl)) for line in text.split("\n")) + text.count("\n") * 0  # headings counted as lines

# ---------- scorers ----------
VAULT_SKILLS = {s.lower() for v in VAULT["skills"].values() for s in v}
VAULT_TEXT = json.dumps(VAULT).lower()

def score(r):
    text = to_text(r)
    low = text.lower()
    bullets = [b for j in r["experience"] for b in j["bullets"]] + [p["bullet"] for p in r["projects"]]
    bullet_text = " ".join(bullets) + " " + r["summary"]
    skills_text = " ".join(" ".join(v) for v in r["skills"].values())

    # 1) Workday-style per-qualification grade (v2): WHERE the evidence sits matters.
    #    work bullets 1.0 | summary 0.6 | projects 0.6 | skills list 0.4
    exp_text = " ".join(b for j in r["experience"] for b in j["bullets"])
    proj_text = " ".join(p["bullet"] for p in r["projects"])
    per = {}
    for q in REQS:
        if q.get("check") == "years>=4":
            per[q["id"]] = 1.0 if r["years"] >= 4 else 0.0; continue
        per[q["id"]] = max(req_hits(exp_text, q), 0.6 * req_hits(r["summary"], q),
                           0.6 * req_hits(proj_text, q), 0.4 * req_hits(skills_text, q))
    req = [per[q["id"]] for q in REQS if q["type"] in ("required", "responsibility")]
    pref = [per[q["id"]] for q in REQS if q["type"] == "preferred"]
    all_req = all(v >= 0.7 for v in req)
    pref_met = sum(v >= 0.7 for v in pref)
    grade = "A" if all_req and pref_met >= 5 else "B" if all_req else "C" if sum(v >= 0.7 for v in req) >= 5 else "D"
    grade_score = 0.6 * sum(req) / len(req) + 0.4 * sum(pref) / len(pref)

    # 2) knockouts visible on resume
    knock_ok = has(low, JD["knockouts"][1]["terms"])

    # 3) semantic similarity to JD (TF-IDF)
    tf = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit([JD["text"], text])
    sem = float(cosine_similarity(tf.transform([JD["text"]]), tf.transform([text]))[0, 0])

    # 4) truth: every skill listed must exist in vault; injected keywords not backed by vault = violation
    unsupported = [s for v in r["skills"].values() for s in v if s.lower() not in VAULT_SKILLS and s.lower() not in VAULT_TEXT]
    stuffed = r["cfg"]["stuffing"]
    truth_ok = not unsupported and not stuffed

    # 5) keyword stuffing: any core term repeated too often
    max_rep = max(low.count(t) for t in JD["core_terms"])
    stuffing_pen = max(0, max_rep - 6) * 0.02 + (0.15 if stuffed else 0)

    # 6) recruiter 6-second skim: top block = header + headline + summary + first job's first 2 bullets
    top = " ".join([r["headline"], r["summary"]] + (r["experience"][0]["bullets"][:2] if r["experience"] else []))
    top_req = sum(1 for q in REQS if q["type"] == "required" and "terms" in q and has(top, q["terms"]))
    title_hit = has(r["headline"] + " " + r["summary"], JD["target_title_terms"])
    quant = sum(bool(re.search(r"\d", b)) for b in bullets) / max(1, len(bullets))
    lens = [len(b.split()) for b in bullets]
    concise = sum(12 <= n <= 30 for n in lens) / max(1, len(lens))
    skim = 0.35 * (top_req / 5) + 0.15 * title_hit + 0.3 * quant + 0.2 * concise

    # 7) fit on one page (estimate; finalists are re-checked with a real PDF render)
    lines = est_lines(text)
    one_page = lines <= 52
    fill = min(1, lines / 48)  # reward using the page, not half-empty

    jd_low = JD["text"].lower()
    req_terms = " ".join(t for q in REQS for t in q.get("terms", []) + q.get("depth_terms", []))
    irrelevant = [x for v in r["skills"].values() for x in v
                  if not any(w in jd_low or w in req_terms for w in re.findall(r"[a-z/]{3,}", x.lower()))]
    total = (0.40 * grade_score + 0.12 * sem / 0.35 + 0.28 * skim + 0.15 * fill + 0.05 * knock_ok) - stuffing_pen - 0.01 * len(irrelevant)
    if not truth_ok: total -= 0.5
    if not one_page: total -= 0.3
    return {"total": round(total, 4), "grade": grade, "grade_score": round(grade_score, 3), "per": per,
            "sem": round(sem, 3), "skim": round(skim, 3), "quant": round(quant, 2), "concise": round(concise, 2),
            "lines": lines, "one_page": one_page, "truth_ok": truth_ok, "stuff_pen": round(stuffing_pen, 3), "knockout_ok": knock_ok, "irrelevant": irrelevant}

def all_configs():
    keys = list(KNOBS)
    for vals in itertools.product(*KNOBS.values()):
        yield dict(zip(keys, vals))
