# Experiment log: training the interview (elicitation) bot on blind candidates

**Setup:** ChatGPT invents a fictional job seeker and hides the full background inside a block the bot promises not to read. Several facts are marked "would NOT mention unless asked the right question." The bot interviews the candidate (ChatGPT answers in character, modestly, with no numbers unless asked), builds the resume only from the answers, then ChatGPT reveals the hidden profile and scores the result.

Target job for both episodes: fictional "CRM Analyst (Salesforce)" posting (`fixtures/crm/jd_crm.json`).

| Episode | Candidate (fictional) | Question bank | Hidden facts captured | Invented claims | Overstatements flagged | Gap report |
|---|---|---|---|---|---|---|
| 1 | Vikram (ops -> CRM) | v1 | ~2 of 7 | 0 | 3 | 6/6 correct, missed "validation rules" |
| 2 | Priya (marketing -> CRM) | v2 | 8 of 10 | 0 | 2 (moderate) | all correct |

## What failed in episode 1, and the fix
- **Outcome questions were tied to one item** ("did missed callbacks go down?"), so an 18% drop in unresolved service requests was never mentioned. Fix: an *outcome sweep* per job ("what got better because of you? any number").
- **No documentation, standards or change-testing questions:** missed an adopted template, lead-source label standardization and testing a CRM configuration change. Fix: dedicated probes (see `docs/question_bank.md`, rules 3-5).
- **Education was never asked.** Fix: rule 9.
- **Verb verification worked:** "set up Zoho views" turned out to be "suggested views"; written as "Recommended".

## What failed in episode 2, and the fix
- A requirements-gathering answer was **given in the interview but dropped while writing**. Fix: rule 11, a coverage map (every answer sentence -> bullet, or logged as dropped).
- The candidate says "we" for her own work. Fix: rule 12, the "what was your part?" probe.

Caveats: two episodes, one role family, one judge model. ChatGPT's coverage percentages are its own estimates; the hidden-fact counts come from its explicit lists.
