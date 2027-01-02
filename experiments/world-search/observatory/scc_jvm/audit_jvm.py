"""Reconcile local provider streams without printing agent payloads."""
import collections
import gzip
import hashlib
import json
from pathlib import Path
import sys
from fixtures import ROOT, digest

def check(ok,why):
    if not ok: raise ValueError(why)

def lines(path):
    if path.exists():
        with path.open('rb') as f:
            for row in f:
                if row.endswith(b'\n'): yield json.loads(row)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def audit(arm,terminal=False):
    check(arm in ('E','F'),'Unknown condition')
    path=ROOT/arm/'attempt'
    rows=list(lines(path/'meter.jsonl'))
    events=collections.Counter(r['event'] for r in rows)
    def of(kind):
        result={r['id']:r for r in rows if r['event']==kind}
        check(len(result)==events[kind],'Duplicate '+kind)
        return result
    asked,counted,reserved,settled,traced,refused=map(of,('request','count','reserve','settle','trace','refuse'))
    check(events['agent-start']==1 and (path/'task/acp.session.json').is_file(),'Check real ACP session')
    check(not refused,'Inspect refusals before accepting ledger')
    feedback=set()
    total=0
    for uid,r in settled.items():
        total+=r['prompt']+r['completion']
        check(total==r['used'],'Usage drift')
        if uid not in traced and not terminal:continue
        t=traced[uid]
        with gzip.open(path/'meter.streams'/(uid+'.stream.gz')) as f:
            raw=f.readline().rstrip(b'\n')
            body=json.loads(raw)
            response=f.read()
        check(sha(raw)==counted[uid]['digest'] and sha(response)==t['response_sha256']
              and t['response_bytes']==len(response) and t['terminal'] and not t['error'],'Transport')
        check(body['model']=='qwen3.8-flash-next' and body['temperature']==1 and
              body['chat_template_kwargs']=={'enable_thinking':True,'reasoning_effort':'xhigh'} and
              256<=body['max_tokens']<=32768,'Sampling')
        usage=next(json.loads(x[6:])['usage'] for x in reversed(response.splitlines())
                   if x.startswith(b'data: {') and json.loads(x[6:]).get('usage'))
        check(usage['prompt_tokens']==r['prompt']==reserved[uid]['prompt'] and
              usage['completion_tokens']==r['completion'] and
              usage['total_tokens']==r['prompt']+r['completion'],'Usage')
        seen={m['tool_call_id'] for m in body['messages'] if m['role']=='tool'}
        check(seen==set(counted[uid]['feedback']),'Feedback ids')
        feedback.update(seen)
    tools=list(lines(path/'task/acp.tools.jsonl'))
    if terminal:
        balance=json.loads((path/'balance.json').read_text())
        check(balance['closed'] and balance['used']==total and not any(
              balance[k] for k in ('held','unresolved','preparing','active')),'Open balance')
        check(asked.keys()==counted.keys()==reserved.keys()==settled.keys()==traced.keys()
              and len(asked)==balance['calls'],'Receipt sets')
        check((path/'task/removed.json').exists(),'Missing retirement')
        if (path/'task/submission.json').exists():
            exports=json.loads((path/'task/submission.json').read_text())['files']
            check(all(digest(ROOT/arm/'candidate'/k)==v['sha256'] for k,v in exports.items()),'Export digest')
    return dict(arm=arm,events=events,charged=total,generated=sum(x['completion'] for x in settled.values()),
                feedback=len(feedback),tool_events=len(tools))

if __name__=='__main__':
    for arm in sys.argv[1:]:
        print(json.dumps(audit(arm,terminal=(ROOT/(arm+'-end.json')).is_file())))
