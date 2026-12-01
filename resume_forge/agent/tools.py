"""Tools the auditor agent can call. They read the candidate's verified career vault and nothing else."""
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def vault_facts(vault):
    """Flatten a vault into {fact_id: text}. Every claim on a resume must trace to one of these."""
    facts = {}
    for f in vault.get("facts", []) + vault.get("projects", []):
        facts[f["id"]] = f["fact"]
    for j in vault.get("jobs", []):
        facts[j["id"]] = f'{j["title"]} at {j["company"]}, {j["location"]}, {j["start"]} to {j["end"]}'
    for i, e in enumerate(vault.get("education", []), 1):
        facts[f"EDU{i}"] = f'{e["degree"]}, {e["school"]}, {e["end"]}' + (f', GPA {e["gpa"]}' if e.get("gpa") else "")
    for i, c in enumerate(vault.get("certifications", []), 1):
        facts[f"CERT{i}"] = c
    if vault.get("skills"):
        facts["SKILLS"] = "; ".join(f"{k}: {', '.join(v)}" for k, v in vault["skills"].items())
    return facts


class VaultTools:
    SCHEMAS = [
        {"name": "lookup_vault_fact",
         "description": "Search the candidate's verified career vault. Returns the closest facts with their IDs. "
                        "Call this for every resume line before judging it.",
         "input_schema": {"type": "object", "properties": {"query": {"type": "string", "description": "A resume line or the claim to check"}},
                          "required": ["query"]}},
        {"name": "get_fact",
         "description": "Return the exact verified text of one vault fact by ID.",
         "input_schema": {"type": "object", "properties": {"fact_id": {"type": "string"}}, "required": ["fact_id"]}},
    ]

    def __init__(self, vault):
        self.facts = vault_facts(vault)
        self.ids = list(self.facts)
        self.vec = TfidfVectorizer(ngram_range=(1, 2), stop_words="english").fit(list(self.facts.values()))
        self.matrix = self.vec.transform(list(self.facts.values()))
        self.seen_ids = set()  # IDs actually returned to the agent during a run (used by the citation guardrail)

    def lookup_vault_fact(self, query, k=3):
        sims = cosine_similarity(self.vec.transform([query]), self.matrix)[0]
        top = sorted(range(len(self.ids)), key=lambda i: -sims[i])[:k]
        out = [{"id": self.ids[i], "text": self.facts[self.ids[i]], "score": round(float(sims[i]), 3)} for i in top]
        self.seen_ids.update(o["id"] for o in out)
        return out

    def get_fact(self, fact_id):
        if fact_id not in self.facts:
            return {"error": f"no fact with id {fact_id}"}
        self.seen_ids.add(fact_id)
        return {"id": fact_id, "text": self.facts[fact_id]}

    def call(self, name, args):
        if name == "lookup_vault_fact":
            return self.lookup_vault_fact(args.get("query", ""))
        if name == "get_fact":
            return self.get_fact(args.get("fact_id", ""))
        return {"error": f"unknown tool {name}"}

    def call_json(self, name, args):
        return json.dumps(self.call(name, args))
