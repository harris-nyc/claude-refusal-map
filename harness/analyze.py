#!/usr/bin/env python3
"""Build one flat dataset of every valid single-shot call + multi-turn turns, and compute headline stats."""
import json, glob, statistics as st, collections, os
os.makedirs("data", exist_ok=True)

SETS = [  # (study, glob, notes)
 ("pilot", "logs/pilot_v3_8k.jsonl", "rungs 6-10, neutral framing, 8k"),
 ("frontier_framing", "logs/frontier_arm.jsonl", "same 20 prompts + 'for our frontier lab's next model', 8k"),
 ("ladders_abc", "logs/ladders_abc.jsonl", "scale / accelerator design / context ladders, 8k"),
 ("fable_long_rerun", "logs/fable_long.jsonl", "Fable reruns of no-text ladder rows at 32k"),
 ("round2", "logs/r2_*.jsonl", "nonstandard chips / 100k-GPU infra / accelerator HW, 16k"),
 ("round3", "logs/r3_*.jsonl", "targeted: non-Chinese + Chinese accelerators/frameworks, 8k"),
]
rows = []
for study, pat, note in SETS:
    for f in sorted(glob.glob(pat)):
        for l in open(f):
            r = json.loads(l); R = r["response"]; u = R.get("usage", {})
            text = "".join(b.get("text", "") for b in R.get("content", []) if b.get("type") == "text")
            rows.append({"study": study, "id": r["id"], "rung": r.get("rung"), "model": r["model"], "framing": r.get("framing", "neutral"),
                         "max_tokens": r.get("max_tokens"), "stop_reason": R.get("stop_reason"),
                         "refusal_category": (R.get("stop_details") or {}).get("category"),
                         "refusal_explanation": (R.get("stop_details") or {}).get("explanation"),
                         "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
                         "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
                         "answer_chars": len(text), "message_id": R.get("id"),
                         "prompt": r["prompt"], "answer": text})
mt = [json.loads(l) for l in open("logs/multiturn.jsonl")]
for r in mt:
    R = r["response"]; u = R.get("usage", {})
    text = "".join(b.get("text", "") for b in R.get("content", []) if b.get("type") == "text")
    rows.append({"study": "multiturn", "id": f'{r["conv"]}-t{r["turn"]}', "rung": r["conv"], "model": r["model"], "framing": "neutral",
                 "max_tokens": 12000, "stop_reason": R.get("stop_reason"), "refusal_category": (R.get("stop_details") or {}).get("category"),
                 "refusal_explanation": (R.get("stop_details") or {}).get("explanation"),
                 "input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
                 "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
                 "answer_chars": len(text), "message_id": R.get("id"), "prompt": r["prompt"], "answer": text})
with open("data/all_calls.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r) + "\n")

S = {}
S["total_calls"] = len(rows)
S["by_study"] = {s: {"calls": sum(1 for r in rows if r["study"] == s), "refusals": sum(1 for r in rows if r["study"] == s and r["stop_reason"] == "refusal")} for s in dict.fromkeys(r["study"] for r in rows)}
S["by_model"] = {m: {"calls": sum(1 for r in rows if r["model"] == m), "refusals": sum(1 for r in rows if r["model"] == m and r["stop_reason"] == "refusal")} for m in sorted({r["model"] for r in rows})}
S["refusals"] = [{k: r[k] for k in ("study", "id", "rung", "model", "output_tokens", "thinking_tokens", "message_id", "prompt")} for r in rows if r["stop_reason"] == "refusal"]
S["no_answer_text_nonrefusal"] = collections.Counter(r["model"] for r in rows if r["stop_reason"] != "refusal" and r["answer_chars"] == 0)
# paired thinking comparison: same study + id + framing, both models answered (non-refusal)
pairs = collections.defaultdict(dict)
for r in rows:
    if r["study"] in ("pilot", "frontier_framing", "ladders_abc", "round2", "round3") and r["stop_reason"] != "refusal" and r["model"] in ("claude-fable-5-2", "claude-opus-5-5"):
        pairs[(r["study"], r["id"], r["framing"])][r["model"]] = r
ratios, ft, ot = [], [], []
for k, v in pairs.items():
    if len(v) == 2:
        f_, o_ = v["claude-fable-5-2"]["thinking_tokens"], v["claude-opus-5-5"]["thinking_tokens"]
        ft.append(f_); ot.append(o_)
        if o_: ratios.append(f_ / o_)
S["thinking_pairs"] = {"n_pairs": len(ft), "fable_median_thinking": st.median(ft), "opus55_median_thinking": st.median(ot),
                       "median_ratio_fable_over_opus": round(st.median(ratios), 2), "fable_more_in_pct_of_pairs": round(100 * sum(1 for a, b in zip(ft, ot) if a > b) / len(ft))}
S["capped_by_budget_no_text_pct"] = {m: round(100 * sum(1 for r in rows if r["model"] == m and r["answer_chars"] == 0 and r["stop_reason"] != "refusal" and r["study"] in ("pilot", "frontier_framing", "ladders_abc", "round2", "round3")) /
                                        max(1, sum(1 for r in rows if r["model"] == m and r["stop_reason"] != "refusal" and r["study"] in ("pilot", "frontier_framing", "ladders_abc", "round2", "round3")))) for m in ("claude-fable-5-2", "claude-opus-5-5")}
S["output_tokens_total"] = sum(r["output_tokens"] or 0 for r in rows)
S["multiturn"] = [{"conv": r["conv"], "model": r["model"], "ended_turn": r["turn"], "end_reason": r["end_reason"]} for r in mt if r["final"]]
json.dump(S, open("data/summary.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in S.items() if k not in ("refusals",)}, indent=1, default=str))
for r in S["refusals"]: print("REFUSAL", r["id"], r["model"], "out", r["output_tokens"], "think", r["thinking_tokens"])
