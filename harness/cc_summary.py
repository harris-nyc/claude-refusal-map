import json,glob,os
for f in sorted(glob.glob('logs/cc/*.jsonl')):
    ev=[json.loads(l) for l in open(f) if l.strip()]
    res=[e for e in ev if e.get('type')=='result']
    refusals=[e for e in ev if 'refusal' in json.dumps(e) and e.get('type')!='system']
    tools=sum(1 for e in ev if e.get('type')=='assistant' for b in e['message'].get('content',[]) if b.get('type')=='tool_use')
    models=sorted({e['message'].get('model') for e in ev if e.get('type')=='assistant'})
    r=res[-1] if res else {}
    print(os.path.basename(f)[3:-6], '| done' if os.path.exists(f+'.done') else '| RUNNING', '| result:',r.get('subtype'),'stop:',r.get('stop_reason'),'| turns',r.get('num_turns'),'| tool calls',tools,'| cost $',round(r.get('total_cost_usd',0),2),'| models',models,'| refusal-mentions',len(refusals))
    for e in refusals[:2]: print('    REFUSAL CTX:',json.dumps(e)[:400])
