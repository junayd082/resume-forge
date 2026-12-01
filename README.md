# Resume Forge

**A truth-locked, multi-model resume system:** it interviews a candidate, writes a job-tailored resume using only verified facts, scores it the way AI resume screeners grade (one qualification at a time), and has two different AI models audit each other's work.

> Designed and directed by Junaid Chinnakotla; built with AI-assisted development (Claude), with ChatGPT as the independent judge.
> **All test candidates in this repo are fictional.** The results are from real runs.

---

## Why

AI screeners (for example, Workday's LLM-based grading) now check each qualification against the parsed resume and can filter out applications that don't meet minimum requirements. Keyword stuffing and invented experience fail; *clear, true evidence for every requirement* wins. Resume Forge is built around that.

## How it works

```mermaid
flowchart TD
  A[Job posting] --> B[Requirement map<br/>knockouts / required / preferred]
  C[Candidate interview<br/>trained question bank] --> D[Career vault<br/>every fact tagged with its source answer]
  B --> E[Variant search<br/>55,296 strategy combinations]
  D --> E
  E --> F[Scorers: per-requirement grade,<br/>parse check, stuffing, 6-second skim, truth]
  F --> G[Shortlist: every requirement fully proven]
  G --> H[Blind tournament<br/>second model ranks unlabeled finalists]
  H --> I[Edit demands through truth lock]
  I --> J[Adversarial truth audit]
  J --> K[One-page DOCX + PDF<br/>+ gap report]
```

**The truth lock:** the generator can only rephrase facts in the vault. Every phrasing variant is pre-written to stay inside its fact, and a test (`tests/test_truth_lock.py`) fails the build if any bullet or skill can't be traced back.

## Results (real runs, fictional candidates)

### 1. Variant search: "Maya", Senior Data Analyst (`experiments/run_variant_search.py`)
- **55,296 versions** scored in 246 s; **0 truth violations** in the top 200.
- Grades across all versions: A 31,104 · B 13,824 · C 10,368 (the stricter v2 judge spreads them out; v1 rated almost everything A).
- The **top 200 sit within 0.0166 points** of each other, so the formula alone can't pick a winner.
- **Keyword stuffing** (adding posting terms the candidate can't back up) drops the average score from 0.78 to 0.13. The best stuffed version ranks 27,649th. (The scorer penalizes it by design: unsupported terms fail the truth check.)
- Which choices mattered most, besides stuffing ([knob_importance.csv](results/variant_search/knob_importance.csv)):

| Setting | Spread in mean score | Best value |
|---|---|---|
| Bullet wording | 0.084 | result-first or posting-mirrored (plain wording is worst) |
| Bullet selection | 0.050 | coverage > relevance > chronological |
| Bullets for current job | 0.030 | more is better, up to the one-page limit |
| Summary | 0.030 | any summary beats none |
| Skills order | 0.027 | posting order |
| Section order | 0.000 | doesn't matter |

Full leaderboard: [results/variant_search/leaderboard_top200.csv](results/variant_search/leaderboard_top200.csv)

### 2. Final selection (`experiments/run_final_selection.py`)
- 216 focused candidates tried; **72 prove all 13 requirements**.
- Chosen version: **grade A, 13/13 requirements fully proven, one page, 12/12 bullets parse intact** from the real PDF.

### 3. Two-model tribunal ([docs/tribunal_log.md](docs/tribunal_log.md))
- **Blind tournament:** ChatGPT ranked Claude's pick first out of 4 unlabeled finalists, and its ranking matched the scorer's.
- **Truth lock:** rejected a ChatGPT edit that would have invented a claim ("defined KPIs").
- **Adversarial audit:** ChatGPT caught **4 overstatements** in Claude's wording; all were fixed. Each model caught errors the other missed.

### 4. Interview bot training ([docs/elicitation_training_log.md](docs/elicitation_training_log.md))
| Episode | Question bank | Hidden facts captured | Invented claims |
|---|---|---|---|
| 1 (Vikram) | v1 | ~2 of 7 | 0 |
| 2 (Priya) | v2 | **8 of 10** | 0 |

The prompt failure behind episode 1: outcome questions were tied to a single item, so candidates never mentioned other results. Rewriting them as an open "outcome sweep" (plus documentation, standards and change-testing probes) is what drove the jump.

### Findings worth knowing
- **Proof location matters:** a keyword only in the skills list counts for little; the same keyword inside a work bullet counts fully.
- **Coverage selection** (each new bullet must prove something not yet proven) doesn't raise the *count* of fully proven requirements at a fixed page budget, but it consistently raises *total evidence strength* (`tests/test_scoring.py`).
- **The formula plateaus:** the top versions sit within a tiny score band, so the final choice needs judgment (complete proof first, then page use) or a second model.

Sample outputs: [`results/samples/`](results/samples/)

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # LibreOffice is needed for DOCX -> PDF
make test       # 9 tests: truth lock, scoring, real PDF round trip
make final      # fast: focused search + render the chosen resume
make search     # full 55,296-variant search (a few minutes)
make samples    # rebuild the interview-built test resumes
```

## Repo map
```
resume_forge/variant_search.py   generator + scorers (Workday-style grade, stuffing, skim, truth)
resume_forge/render.py           the one fixed ATS-safe format + PDF parse check
fixtures/maya/                   fictional candidate vault + job posting
fixtures/crm/                    fictional interview-built candidates (each fact cites its answer)
experiments/                     reproducible experiment scripts
results/                         leaderboard, setting importance, summaries, sample PDFs
docs/                            question bank, tribunal and training logs
tests/                           pytest suite (runs in CI with LibreOffice)
```

## Honest limits
- The scorers **approximate** how AI screeners grade; they are not any vendor's real system.
- ChatGPT judgments came from its web interface and are summarized, not raw API logs.
- Interview training so far: 2 blind episodes, 1 role family. More episodes and real application outcomes (callbacks) are the next step.

## License
MIT
