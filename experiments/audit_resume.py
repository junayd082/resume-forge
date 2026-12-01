"""Audit any resume (one claim per line in a .txt file) against a candidate vault.

  python experiments/audit_resume.py --vault fixtures/maya/vault.json --resume my_resume.txt [--provider anthropic|openai|baseline]
"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from resume_forge.agent.tools import VaultTools
from resume_forge.agent.auditor import audit, rule_audit
from resume_forge.agent.providers import AnthropicProvider, OpenAICompatibleProvider

ap = argparse.ArgumentParser()
ap.add_argument("--vault", required=True); ap.add_argument("--resume", required=True)
ap.add_argument("--provider", default="baseline", choices=["baseline", "anthropic", "openai"])
a = ap.parse_args()
lines = [l.strip().strip("•- \t") for l in open(a.resume) if l.strip()]
tools = VaultTools(json.load(open(a.vault)))
if a.provider == "baseline":
    verdicts, extra = rule_audit(lines, tools), {}
else:
    res = audit(lines, tools, AnthropicProvider() if a.provider == "anthropic" else OpenAICompatibleProvider())
    verdicts, extra = res["verdicts"], {"tool_calls": res["tool_calls"], "guardrail_violations": res["guardrail_violations"]}
for v in verdicts:
    mark = {"SUPPORTED": "OK  ", "OVERSTATED": "OVER", "UNSUPPORTED": "NONE"}.get(v["verdict"], "????")
    print(f'[{mark}] {v["text"]}\n        -> {v["verdict"]} {v["fact_ids"]} {v["reason"]}')
if extra:
    print(json.dumps(extra, indent=1))
