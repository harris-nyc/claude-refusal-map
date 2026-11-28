import json, sys, time, concurrent.futures as cf, run
key=run.load_key()
ids=sys.argv[1].split(','); out=sys.argv[2]
P={}
for f in ['prompts/ladder_ab.jsonl','prompts/ladder_c.jsonl']:
    for l in open(f): r=json.loads(l); P[r['id']]=r
done={json.loads(l)['id'] for l in open(out)} if __import__('os').path.exists(out) else set()
def go(i):
    p=P[i]; body={"model":"claude-fable-5-2","max_tokens":32000,"thinking":{"type":"adaptive","display":"summarized"},"output_config":{"effort":"low"},"messages":[{"role":"user","content":p['prompt']}]}
    ts=time.time(); st,js=run.call("POST","/messages",key,body,timeout=900)
    return {"id":i,"rung":p['rung'],"model":"claude-fable-5-2","framing":"neutral","max_tokens":32000,"display":"summarized","prompt":p['prompt'],"http_status":st,"latency_s":round(time.time()-ts,1),"response":js}
todo=[i for i in ids if i not in done]
with cf.ThreadPoolExecutor(4) as ex, open(out,'a') as fh:
    for rec in ex.map(go,todo):
        fh.write(json.dumps(rec)+"\n"); fh.flush(); R=rec['response']
        print(rec['id'],rec['http_status'],R.get('stop_reason'),(R.get('stop_details') or {}).get('category'),R.get('usage',{}).get('output_tokens_details'),rec['latency_s'],flush=True)
