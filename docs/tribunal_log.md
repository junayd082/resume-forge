# Experiment log: two-model tribunal (Claude + ChatGPT)

All candidates are **fictional**. ChatGPT was used through its public web interface; transcripts are summarized here, numbers are as reported.

## Run A: blind tournament (Maya, Senior Data Analyst)
- Four finalists from the variant search were relabeled "Resume 1-4" so the judge could not tell which one Claude picked.
- **ChatGPT ranked Claude's pick first** (its "Resume 3", grade A). Its full order (3, 1, 4, 2) matched the scorer's order.
- ChatGPT then issued 6 edit demands. Each one went through the **truth lock** (accepted only if a vault fact backs it):

| Demand | Result |
|---|---|
| Say "member engagement data" | Accepted (backed by the outreach A/B test fact) |
| Add "query optimization" to summary | Accepted (backed by the 70% query-runtime fact) |
| Emphasize "defined KPIs with stakeholders" | **Rejected:** the vault only says she *presented* findings. The truth lock also exposed that Claude's own wording had overstated this; fixed. |
| Clarify leadership dashboard wording | Accepted |
| Keep A/B bullet whole | No change needed |
| Add tenure label to the job | Rejected: dates already show it |

## Run B: adversarial truth audit
ChatGPT received the revised resume **plus the vault** and was told to attack every line. It found **4 overstatements in Claude's wording**, all accepted:
- "Ensured HIPAA-compliant handling" -> "Applied HIPAA minimum-necessary rules in data-quality checks" (narrower, matches the fact)
- Summary blended two separate SQL accomplishments -> split
- "member engagement data" -> "member outreach and retention programs" (source not explicitly verified)
- "prioritize ... for retention outreach" -> "target ... for retention calls" (exact fact wording)

**Lesson:** each model caught errors the other missed. Final grade from both: A, 13/13 requirements fully proven.
