"""Tool-calling truth auditor: loop mechanics, guardrails and API adapters (no network needed)."""
import json
import pytest
from pathlib import Path
from resume_forge.agent.tools import VaultTools
from resume_forge.agent.auditor import audit, rule_audit
from resume_forge.agent import providers as P

ROOT = Path(__file__).resolve().parent.parent
VAULT = json.load(open(ROOT / "fixtures/maya/vault.json"))
EVAL = json.load(open(ROOT / "experiments/auditor_eval_set.json"))["lines"]
LINES = [x["text"] for x in EVAL[:3]]


def honest_policy(transcript):
    """Looks up every line, then answers citing only IDs the tool returned."""
    if len(transcript) == 1:
        return {"text": None, "tool_calls": [{"id": f"c{i}", "name": "lookup_vault_fact", "args": {"query": l}} for i, l in enumerate(LINES, 1)]}
    results = transcript[-1]["results"]
    verdicts = [{"line": i, "verdict": "SUPPORTED", "fact_ids": [json.loads(r["content"])[0]["id"]], "reason": "matches"}
                for i, r in enumerate(results, 1)]
    return {"text": json.dumps({"verdicts": verdicts}), "tool_calls": []}


def test_lookup_finds_the_source_fact():
    t = VaultTools(VAULT)
    for x in EVAL:
        if x["label"] == "SUPPORTED":
            assert t.lookup_vault_fact(x["text"], k=3)[0]["id"] == x["fact"], x["text"]


def test_honest_agent_runs_tool_loop_without_violations():
    res = audit(LINES, VaultTools(VAULT), P.ScriptedProvider(honest_policy))
    assert res["tool_calls"] == len(LINES) and res["guardrail_violations"] == []
    assert [v["fact_ids"][0] for v in res["verdicts"]] == ["F1", "F2", "F3"]


def test_guardrail_rejects_invented_fact_ids():
    cheat = lambda tr: {"text": json.dumps({"verdicts": [{"line": i, "verdict": "SUPPORTED", "fact_ids": ["F99"]} for i in (1, 2, 3)]}), "tool_calls": []}
    res = audit(LINES, VaultTools(VAULT), P.ScriptedProvider(cheat))
    assert all(v["verdict"] == "UNVERIFIED" for v in res["verdicts"])
    assert sum(v["type"] == "uncited_or_invented_fact_id" for v in res["guardrail_violations"]) == 3


def test_guardrail_rejects_real_ids_the_agent_never_looked_up():
    lazy = lambda tr: {"text": json.dumps({"verdicts": [{"line": i, "verdict": "SUPPORTED", "fact_ids": ["F1"]} for i in (1, 2, 3)]}), "tool_calls": []}
    res = audit(LINES, VaultTools(VAULT), P.ScriptedProvider(lazy))
    assert all(v["verdict"] == "UNVERIFIED" for v in res["verdicts"])


def test_missing_lines_and_malformed_output_are_handled():
    calls = {"n": 0}
    def flaky(tr):
        calls["n"] += 1
        if calls["n"] == 1:
            return {"text": "Here you go! (not JSON)", "tool_calls": []}
        return {"text": json.dumps({"verdicts": [{"line": 1, "verdict": "UNSUPPORTED", "fact_ids": []}]}), "tool_calls": []}
    res = audit(LINES, VaultTools(VAULT), P.ScriptedProvider(flaky))
    types = [v["type"] for v in res["guardrail_violations"]]
    assert "malformed_final_answer" in types and types.count("missing_verdict") == 2
    assert res["verdicts"][0]["verdict"] == "UNSUPPORTED"


def test_baseline_never_flags_true_lines_and_catches_number_inflation():
    t = VaultTools(VAULT); v = rule_audit([x["text"] for x in EVAL], t)
    for x, r in zip(EVAL, v):
        if x["label"] == "SUPPORTED":
            assert r["verdict"] == "SUPPORTED", x["text"]
        if x.get("kind") == "number":
            assert r["verdict"] != "SUPPORTED", x["text"]


@pytest.mark.parametrize("cls,env", [(P.AnthropicProvider, {"ANTHROPIC_API_KEY": "k"}), (P.OpenAICompatibleProvider, {"OPENAI_API_KEY": "k"})])
def test_adapters_send_tool_schemas_and_parse_tool_calls(monkeypatch, cls, env):
    for k, val in env.items():
        monkeypatch.setenv(k, val)
    sent = {}
    def fake_post(url, headers, body, timeout=120):
        sent.update(url=url, body=body)
        if cls is P.AnthropicProvider:
            return {"content": [{"type": "tool_use", "id": "t1", "name": "lookup_vault_fact", "input": {"query": "x"}}]}
        return {"choices": [{"message": {"content": None, "tool_calls": [{"id": "t1", "type": "function",
                "function": {"name": "lookup_vault_fact", "arguments": "{\"query\": \"x\"}"}}]}}]}
    monkeypatch.setattr(P, "_post", fake_post)
    tr = [{"role": "user", "text": "hi"},
          {"role": "assistant", "text": None, "tool_calls": [{"id": "t0", "name": "get_fact", "args": {"fact_id": "F1"}}]},
          {"role": "tool", "results": [{"id": "t0", "name": "get_fact", "content": "{}"}]}]
    out = cls().complete("sys", tr, VaultTools.SCHEMAS)
    assert out["tool_calls"] == [{"id": "t1", "name": "lookup_vault_fact", "args": {"query": "x"}}]
    tools_sent = sent["body"]["tools"]
    names = [t.get("name") or t["function"]["name"] for t in tools_sent]
    assert names == ["lookup_vault_fact", "get_fact"]
