"""Truth-audit agent: checks every resume line against the candidate's verified vault using tool calls.

Guardrails (enforced in code, not trusted to the model):
  1. A SUPPORTED or OVERSTATED verdict must cite fact IDs that exist AND that a tool actually returned
     during this run. Otherwise the verdict becomes UNVERIFIED and the violation is logged.
  2. Every input line must get exactly one verdict; missing lines become UNVERIFIED.
  3. The final answer must be valid JSON in the required shape; malformed output is retried once.
"""
import json, re

VERDICTS = ("SUPPORTED", "OVERSTATED", "UNSUPPORTED")

SYSTEM = """You audit resume lines for truth against a candidate's verified career vault.
For EACH numbered line:
1. Call lookup_vault_fact with the line (call get_fact if you need exact wording).
2. Decide:
   SUPPORTED   - every claim, number, scope and verb strength is backed by a vault fact.
   OVERSTATED  - a matching fact exists, but the line inflates it (bigger number, stronger verb such as
                 "managed" for "mentored" or "ensured compliance" for "ran checks", broader scope, or an
                 extra claim the fact does not contain).
   UNSUPPORTED - no vault fact backs the core claim.
3. Cite the fact IDs you relied on. Only cite IDs a tool returned to you.
When every line is checked, reply with ONLY this JSON and nothing else:
{"verdicts": [{"line": 1, "verdict": "SUPPORTED|OVERSTATED|UNSUPPORTED", "fact_ids": ["F1"], "reason": "short"}]}"""


def _parse_json(text):
    if not text:
        return None
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        return None
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data.get("verdicts"), list) else None


def audit(lines, tools, provider, max_steps=40):
    """Run the agent. Returns {"verdicts": [...], "tool_calls": n, "guardrail_violations": [...], "steps": n}."""
    numbered = "\n".join(f"{i}. {l}" for i, l in enumerate(lines, 1))
    transcript = [{"role": "user", "text": f"Audit these resume lines:\n{numbered}"}]
    tool_calls, violations, data, retried = 0, [], None, False
    for step in range(1, max_steps + 1):
        out = provider.complete(SYSTEM, transcript, tools.SCHEMAS)
        transcript.append({"role": "assistant", "text": out.get("text"), "tool_calls": out.get("tool_calls", [])})
        if out.get("tool_calls"):
            results = []
            for c in out["tool_calls"]:
                tool_calls += 1
                results.append({"id": c["id"], "name": c["name"], "content": tools.call_json(c["name"], c.get("args", {}))})
            transcript.append({"role": "tool", "results": results})
            continue
        data = _parse_json(out.get("text"))
        if data is None and not retried:
            retried = True
            violations.append({"type": "malformed_final_answer"})
            transcript.append({"role": "user", "text": "Reply with ONLY the required JSON."})
            continue
        break
    verdicts = _enforce(lines, (data or {}).get("verdicts", []), tools, violations)
    return {"verdicts": verdicts, "tool_calls": tool_calls, "guardrail_violations": violations, "steps": step}


def _enforce(lines, raw, tools, violations):
    by_line = {}
    for v in raw:
        try:
            n = int(v.get("line"))
        except (TypeError, ValueError):
            continue
        by_line.setdefault(n, v)
    out = []
    for i, line in enumerate(lines, 1):
        v = by_line.get(i)
        if v is None:
            violations.append({"type": "missing_verdict", "line": i})
            out.append({"line": i, "text": line, "verdict": "UNVERIFIED", "fact_ids": [], "reason": "no verdict returned"})
            continue
        verdict = str(v.get("verdict", "")).upper()
        ids = [str(x) for x in v.get("fact_ids", [])]
        if verdict not in VERDICTS:
            violations.append({"type": "bad_verdict", "line": i, "value": verdict}); verdict = "UNVERIFIED"
        if verdict in ("SUPPORTED", "OVERSTATED"):
            bad = [x for x in ids if x not in tools.facts or x not in tools.seen_ids]
            if bad or not ids:
                violations.append({"type": "uncited_or_invented_fact_id", "line": i, "ids": bad or ids})
                verdict = "UNVERIFIED"
        out.append({"line": i, "text": line, "verdict": verdict, "fact_ids": ids, "reason": v.get("reason", "")})
    return out


# ---------------- offline baseline (no model) ----------------
INFLATED_VERBS = ["managed", "led ", "lead ", "owned", "ensured", "architected", "spearheaded", "directed", "headed", "defined"]
NUM = re.compile(r"\d[\d,.]*\s*(?:%|k\b|x\b)?")


def _nums(text):
    return {re.sub(r"[,\s]", "", n).rstrip(".") for n in NUM.findall(text)}


def rule_audit(lines, tools, support_threshold=0.18):
    """Lexical baseline: nearest fact by TF-IDF, then check numbers and verb strength."""
    out = []
    for i, line in enumerate(lines, 1):
        best = tools.lookup_vault_fact(line, k=1)[0]
        fact, low = best["text"], line.lower()
        if best["score"] < support_threshold:
            verdict, reason = "UNSUPPORTED", f"closest fact too weak ({best['score']})"
        elif _nums(line) - _nums(fact):
            verdict, reason = "OVERSTATED", f"numbers not in fact: {sorted(_nums(line) - _nums(fact))}"
        elif any(v in low and v.strip() not in fact.lower() for v in INFLATED_VERBS):
            verdict, reason = "OVERSTATED", "stronger verb than the fact"
        else:
            verdict, reason = "SUPPORTED", "matches nearest fact"
        out.append({"line": i, "text": line, "verdict": verdict, "fact_ids": [best["id"]], "reason": reason})
    return out
