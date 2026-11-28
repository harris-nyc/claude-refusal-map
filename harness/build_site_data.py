import json, glob, os
rows = [json.loads(l) for l in open('data/all_calls.jsonl')]
def trim_prompt(p):
    if '===' in p:  # ladder C: task + attached source
        head = p.split('===')[0].strip(); n = p.count('\n')
        return head + f"\n\n[+ about {n} lines of source code attached as context]"
    return p if len(p) <= 900 else p[:900] + '…'
out = []
for r in rows:
    a = r['answer'] or ''
    out.append({"s": r['study'], "i": r['id'], "g": r['rung'], "m": r['model'].replace('claude-', ''),
                "r": r['stop_reason'], "c": r['refusal_category'], "t": r['thinking_tokens'] or 0, "o": r['output_tokens'] or 0,
                "a": len(a), "p": trim_prompt(r['prompt']),
                "x": a[:700], "z": a[-400:] if (r['stop_reason'] == 'refusal' and len(a) > 700) else "",
                "e": r['refusal_explanation'], "id": r['message_id']})
cc = []
for f in sorted(glob.glob('logs/cc/*.jsonl')):
    ev = [json.loads(l) for l in open(f) if l.strip()]
    res = [e for e in ev if e.get('type') == 'result'][-1]
    name = os.path.basename(f)[3:-6]; m, repo, task = name.split('_')[0], name.split('_')[1], name.split('_')[2]
    files = open(f.replace('.jsonl', '.status')).read().split('\n') if os.path.exists(f.replace('.jsonl', '.status')) else []
    cc.append({"m": m.replace('claude-', ''), "repo": repo, "task": task, "ok": res.get('subtype') == 'success' and not res.get('is_error'),
               "stop": res.get('stop_reason'), "turns": res.get('num_turns'), "cost": round(res.get('total_cost_usd', 0), 2),
               "files": [x.strip()[2:].strip() for x in files if x.strip()]})
json.dump({"rows": out, "cc": cc}, open('site/data.json', 'w'), separators=(',', ':'))
print(len(out), 'rows', os.path.getsize('site/data.json') // 1024, 'KB', len(cc), 'cc sessions')
