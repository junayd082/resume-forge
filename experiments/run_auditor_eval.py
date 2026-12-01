"""Experiment 4: how well does the truth auditor catch overstated and invented resume lines?

  python experiments/run_auditor_eval.py --provider baseline     # offline lexical baseline (no key)
  python experiments/run_auditor_eval.py --provider anthropic    # Claude agent with tool calls (ANTHROPIC_API_KEY)
  python experiments/run_auditor_eval.py --provider openai       # OpenAI / Vercel AI Gateway agent (OPENAI_API_KEY or AI_GATEWAY_API_KEY)
"""
import argparse, json, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from resume_forge.agent.tools import VaultTools
from resume_forge.agent.auditor import audit, rule_audit
from resume_forge.agent.providers import AnthropicProvider, OpenAICompatibleProvider


def metrics(rows):
    bad = [r for r in rows if r["label"] != "SUPPORTED"]
    good = [r for r in rows if r["label"] == "SUPPORTED"]
    flagged = lambda r: r["pred"] != "SUPPORTED"
    m = {"lines": len(rows),
         "exact_accuracy": round(sum(r["pred"] == r["label"] for r in rows) / len(rows), 3),
         "bad_lines_flagged": f'{sum(flagged(r) for r in bad)}/{len(bad)}',
         "true_lines_wrongly_flagged": f'{sum(flagged(r) for r in good)}/{len(good)}'}
    for lab in ("OVERSTATED", "UNSUPPORTED"):
        sub = [r for r in rows if r["label"] == lab]
        m[f"{lab.lower()}_caught"] = f'{sum(flagged(r) for r in sub)}/{len(sub)}'
    m["missed"] = [r["text"] for r in bad if not flagged(r)]
    m["false_alarms"] = [r["text"] for r in good if flagged(r)]
    return m


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--provider", default="baseline", choices=["baseline", "anthropic", "openai"])
    a = ap.parse_args()
    vault = json.load(open(ROOT / "fixtures/maya/vault.json"))
    items = json.load(open(ROOT / "experiments/auditor_eval_set.json"))["lines"]
    lines = [x["text"] for x in items]
    tools = VaultTools(vault); t = time.time(); extra = {}
    if a.provider == "baseline":
        verdicts = rule_audit(lines, tools)
    else:
        prov = AnthropicProvider() if a.provider == "anthropic" else OpenAICompatibleProvider()
        res = audit(lines, tools, prov); verdicts = res["verdicts"]
        extra = {"model": prov.model, "tool_calls": res["tool_calls"], "guardrail_violations": res["guardrail_violations"]}
    rows = [{**x, "pred": v["verdict"], "cited": v["fact_ids"], "reason": v["reason"]} for x, v in zip(items, verdicts)]
    out = {"provider": a.provider, **extra, "seconds": round(time.time() - t, 1), "metrics": metrics(rows), "rows": rows}
    Path(ROOT / "results").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / f"results/auditor_eval_{a.provider}.json", "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main()
