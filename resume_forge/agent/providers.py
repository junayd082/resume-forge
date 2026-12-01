"""Model adapters. The agent loop speaks one neutral format; each adapter translates it.

Neutral transcript entries:
  {"role": "user", "text": str}
  {"role": "assistant", "text": str|None, "tool_calls": [{"id", "name", "args"}]}
  {"role": "tool", "results": [{"id", "name", "content": str}]}
A provider's complete() returns {"text": str|None, "tool_calls": [...]} .
"""
import json, os, urllib.request, urllib.error


def _post(url, headers, body, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:500]
        hint = {401: "API key rejected: check it is current and copied fully.",
                400: "Request refused: often a zero credit balance (add credits in the Console) or a bad model name.",
                429: "Rate limited: wait a minute and retry."}.get(e.code, "")
        raise RuntimeError(f"API error {e.code}. {hint}\n{detail}") from None


class AnthropicProvider:
    """Claude via the Messages API. Needs ANTHROPIC_API_KEY."""
    def __init__(self, model=None, api_key=None, base_url=None):
        self.model = model or os.environ.get("RF_MODEL", "claude-sonnet-5-5")
        self.key = api_key or os.environ["ANTHROPIC_API_KEY"]
        self.base = (base_url or os.environ.get("RF_ANTHROPIC_BASE", "https://api.anthropic.com")).rstrip("/")

    def complete(self, system, transcript, tools):
        msgs = []
        for m in transcript:
            if m["role"] == "user":
                msgs.append({"role": "user", "content": m["text"]})
            elif m["role"] == "assistant":
                blocks = ([{"type": "text", "text": m["text"]}] if m.get("text") else [])
                blocks += [{"type": "tool_use", "id": c["id"], "name": c["name"], "input": c["args"]} for c in m["tool_calls"]]
                msgs.append({"role": "assistant", "content": blocks})
            else:
                msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": r["id"], "content": r["content"]} for r in m["results"]]})
        out = _post(f"{self.base}/v1/messages", {"x-api-key": self.key, "anthropic-version": "2023-06-01"},
                    {"model": self.model, "max_tokens": 4000, "system": system, "tools": tools, "messages": msgs})
        text = "".join(b["text"] for b in out["content"] if b["type"] == "text") or None
        calls = [{"id": b["id"], "name": b["name"], "args": b["input"]} for b in out["content"] if b["type"] == "tool_use"]
        return {"text": text, "tool_calls": calls}


class OpenAICompatibleProvider:
    """Any OpenAI-style /chat/completions endpoint: OpenAI itself, or Vercel AI Gateway
    (RF_OPENAI_BASE=https://ai-gateway.vercel.sh/v1, RF_MODEL=openai/gpt-5.4, key in AI_GATEWAY_API_KEY)."""
    def __init__(self, model=None, api_key=None, base_url=None):
        self.model = model or os.environ.get("RF_MODEL", "gpt-5.4")
        self.key = api_key or os.environ.get("OPENAI_API_KEY") or os.environ["AI_GATEWAY_API_KEY"]
        self.base = (base_url or os.environ.get("RF_OPENAI_BASE", "https://api.openai.com/v1")).rstrip("/")

    def complete(self, system, transcript, tools):
        msgs = [{"role": "system", "content": system}]
        for m in transcript:
            if m["role"] == "user":
                msgs.append({"role": "user", "content": m["text"]})
            elif m["role"] == "assistant":
                msgs.append({"role": "assistant", "content": m.get("text"),
                             "tool_calls": [{"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": json.dumps(c["args"])}}
                                            for c in m["tool_calls"]] or None})
            else:
                msgs += [{"role": "tool", "tool_call_id": r["id"], "content": r["content"]} for r in m["results"]]
        fn_tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["input_schema"]}} for t in tools]
        out = _post(f"{self.base}/chat/completions", {"authorization": f"Bearer {self.key}"},
                    {"model": self.model, "messages": msgs, "tools": fn_tools})
        msg = out["choices"][0]["message"]
        calls = [{"id": c["id"], "name": c["function"]["name"], "args": json.loads(c["function"]["arguments"] or "{}")}
                 for c in (msg.get("tool_calls") or [])]
        return {"text": msg.get("content"), "tool_calls": calls}


class ScriptedProvider:
    """Deterministic stand-in for tests: a function decides each turn from the transcript."""
    def __init__(self, policy):
        self.policy = policy

    def complete(self, system, transcript, tools):
        return self.policy(transcript)


def provider_from_env():
    if os.environ.get("ANTHROPIC_API_KEY"):
        return AnthropicProvider()
    if os.environ.get("OPENAI_API_KEY") or os.environ.get("AI_GATEWAY_API_KEY"):
        return OpenAICompatibleProvider()
    return None
