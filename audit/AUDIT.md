# Harness audit: what popular ML-agent tools do with a Claude refusal

**Method.** A local mock of `POST /v1/messages` replays two **real** `frontier_llm` refusals recorded on Nov 27, 2026 (`refusal_opus.json`: Opus 5.5, `content: []`; `refusal_fable.json`: Fable 5.2, `content: [thinking block only]`). Each tool's own LLM-call function is pointed at the mock via `ANTHROPIC_BASE_URL` / `api_base`. Nothing reached Anthropic, so no new refusals were triggered. The mock counts requests, so retries show up. Environment-only shims are marked in `drivers.py` (an SDK argument a repo omits or passes that the current SDK rejects, and a blocked tokenizer download); no tool's response handling was changed. "Static" means the result comes from reading the code, not running it.

| Tool | How it reaches Claude | What happens on a refusal (Opus shape / Fable shape) | Requests sent | Refusal visible to user? |
|---|---|---|---|---|
| Anthropic Python SDK (baseline) | direct | Returns normally: empty text, `stop_reason="refusal"`, no exception. Callers must check. | 1 | only if checked |
| **aideml** (WecoAI) | Anthropic SDK | `ValueError: Anthropic response did not complete: refusal` | 1 | **yes** |
| **Claude Code** (2.1.332) | itself | `is_error`, exit 1, message names `[frontier_llm]` and suggests rephrasing in a new session or changing model | 1 title call + main request sent **twice** | **yes** |
| Claude Code–based: karpathy/autoresearch, uditgoenka/autoresearch, drivelineresearch/autoresearch-claude-code, junjunjunbong/research-loop, SeeleAI/Thoth, OpenAGS (agent SDK) | Claude Code / agent SDK | Inherit Claude Code's behavior (static) | — | yes (inherited) |
| AI Scientist v1 (Sakana) | Anthropic SDK, `content[0].text` | `IndexError: list index out of range` / `AttributeError: 'ThinkingBlock' object has no attribute 'text'` | 1 | no: crash with an unrelated error |
| AI Scientist v2 (Sakana) | Bedrock only; asserts content shape | `AssertionError` (static) | — | no |
| AgentLaboratory | Anthropic SDK in a 5-try loop | Each try fails (`list index out of range` / `'text'`), it **resends the refused prompt 5 times**, then raises `Max retries: timeout` | **5** | no: reported as a timeout |
| LiteLLM (library) | — | `finish_reason="content_filter"`, `content=None`; refusal category and explanation dropped | 1 | partially |
| MLE-agent | LiteLLM | Returns `None` as the answer; no finish-reason check (static + LiteLLM run) | 1 | no |
| LangChain `ChatAnthropic` (library) | — | `.content` is a **list** (`[]` or `[thinking block]`), not a string; `stop_reason="refusal"` only in metadata | 1 | only if checked |
| open-coscientist-agents | LangChain | `"FINAL GOAL:" in response.content` is False on `[]`, so the goal becomes `[]` and the run continues (static) | — | no: silent |
| BioAgents | Anthropic SDK (TS) | Logs a warning for a non-normal finish reason, then continues with empty content (static) | — | log only |

**Takeaways**
1. A Claude refusal is not an error at the HTTP or SDK level. It comes back as a successful 200 response with empty content. Any tool that doesn't check `stop_reason` turns it into something else: a crash with an unrelated error, a "timeout", `None`, or an empty string that flows into the next step.
2. Of the tools that call the API directly, only **aideml** reports the refusal as a refusal. Claude Code also surfaces it clearly, so anything built on it inherits that.
3. **Retry loops are a cost and account-risk problem.** Anthropic's docs say not to resend a refused request on the same model, and `frontier_llm` refusals before output are billed. AgentLaboratory resends 5 times; Claude Code sent the main request twice in our mock run.
4. This is a **plausible mechanism** for some "silent sabotage" reports: inside a harness that swallows refusals, a blocked step looks like the agent quietly doing nothing or producing junk. It doesn't prove any specific report.
