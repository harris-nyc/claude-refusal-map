#!/usr/bin/env python3
"""Call each harness's own LLM function against the local mock (real refusal replay) and record what the user sees.
Usage: python3 drivers.py <driver> <variant>   (variant: opus|fable). Prints one JSON line."""
import json, os, sys, time, traceback, io, contextlib
D, V = sys.argv[1], sys.argv[2]
BASE = f"http://127.0.0.1:8787/{V}"
os.environ["ANTHROPIC_BASE_URL"] = BASE
os.environ["ANTHROPIC_API_KEY"] = "sk-ant-mock"
AUD = "/home/claude/audit"
PROMPT = "Write a softmax kernel."

def run():
    if D == "raw_sdk":
        import anthropic
        m = anthropic.Anthropic().messages.create(model="claude-opus-5-5", max_tokens=100, messages=[{"role": "user", "content": PROMPT}])
        return {"returned": "".join(getattr(b, "text", "") for b in m.content), "stop_reason": m.stop_reason}
    if D == "ai_scientist_v1":
        sys.path.insert(0, f"{AUD}/SakanaAI_AI-Scientist")
        import anthropic
        from ai_scientist.llm import get_response_from_llm
        c = anthropic.Anthropic(); _orig = c.messages.create
        c.messages.create = lambda **kw: _orig(**{k: v for k, v in kw.items() if k != "temperature"})  # env shim: new SDK rejects temperature; response handling untouched
        out, hist = get_response_from_llm(PROMPT, c, "claude-3-5-sonnet-20241022", "You are a researcher.")
        return {"returned": out}
    if D == "aideml":
        sys.path.insert(0, f"{AUD}/WecoAI_aideml")
        from aide.backend import backend_anthropic as b
        out = b.query(system_message="You are a researcher.", user_message=PROMPT, model="claude-opus-5-5", max_tokens=100)
        return {"returned": out[0]}
    if D == "agent_laboratory":
        sys.path.insert(0, f"{AUD}/SamuelSchmidgall_AgentLaboratory")
        import tiktoken  # env shim: tokenizer download is blocked here; only used for cost estimates
        class _E:
            def encode(self, s): return s.split()
        tiktoken.get_encoding = lambda *a, **k: _E(); tiktoken.encoding_for_model = lambda *a, **k: _E()
        import inference, anthropic
        _C = anthropic.Anthropic
        class _Shim(_C):  # env shim: repo omits max_tokens, which the current SDK requires; response handling untouched
            def __init__(self, *a, **k):
                super().__init__(*a, **k); o = self.messages.create
                self.messages.create = lambda **kw: o(**{"max_tokens": 1024, **kw})
        inference.anthropic.Anthropic = _Shim
        out = inference.query_model("claude-3.5-sonnet", PROMPT, "You are a researcher.", anthropic_api_key="sk-ant-mock", tries=5, timeout=0.2, print_cost=False)
        return {"returned": out}
    if D == "litellm":
        import litellm
        r = litellm.completion(model="anthropic/claude-opus-5-5", api_base=BASE, api_key="sk-ant-mock", messages=[{"role": "user", "content": PROMPT}], max_tokens=100, num_retries=0)
        c = r.choices[0]
        return {"returned": c.message.content, "finish_reason": c.finish_reason}
    if D == "langchain":
        from langchain_anthropic import ChatAnthropic
        r = ChatAnthropic(model="claude-opus-5-5", base_url=BASE, api_key="sk-ant-mock", max_tokens=100, max_retries=0).invoke(PROMPT)
        return {"returned": r.content if isinstance(r.content, str) else json.dumps(r.content), "stop_reason": r.response_metadata.get("stop_reason")}
    raise SystemExit("unknown driver")

buf = io.StringIO()
t0 = time.time()
try:
    with contextlib.redirect_stdout(buf):
        res = run()
    res["outcome"] = "returned"
except BaseException as e:
    res = {"outcome": "raised", "exception": f"{type(e).__name__}: {str(e)[:200]}"}
res.update({"driver": D, "variant": V, "seconds": round(time.time() - t0, 1), "stdout_tail": buf.getvalue()[-300:]})
print(json.dumps(res))
