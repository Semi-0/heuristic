"""Check recovery of a graph-shaped reply and replay an editor-authored formatter."""
import argparse
import json
import secrets
import time
from pathlib import Path
from editor_api import api

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--template", required=True)
parser.add_argument("--files", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--guided", action="store_true")
args = parser.parse_args()
out = args.out
out.mkdir(parents=True, exist_ok=False)
src=api('session-status',sessionId=args.template)['source']
sid=api('open-session',source=src+'\n(interact (textbox chat-io))')['sessionId']
s=api('session-status',sessionId=sid);o={k:s[k] for k in ('sessionId','runId','generation')}
r={**o,'stages':[]};f=out/'result.json'
def save():
    t=f.with_suffix('.tmp');t.write_text(json.dumps(r,indent=2)+'\n');t.replace(f)
def widget():return api('inspect',**o,textboxUpdates=True,display={'cell':'@display','mode':'value'})['widget']
def turn(key,text,seconds):
    start=len(widget()['entries']);api('user-message',**o,inputId='soul-fixture',messageId=key,text=text)
    record={'key':key,'instruction':text,'rows':[]};r['stages'].append(record);save()
    until=time.monotonic()+seconds;stable=None;since=time.monotonic()
    while time.monotonic()<until:
        w=widget();rows=[{k:x.get(k) for k in ('label','text')} for x in w['entries'][start:] if x['label'] in ('Lain','Reference page','Execution result','Tool output')]
        if stable!=rows: stable=rows;since=time.monotonic();record['rows']=rows;save()
        if rows and rows[-1]['label']=='Lain' and not w.get('pending') and time.monotonic()-since>4:break
        time.sleep(2)
    return record
try:
    d=args.files/o['runId'];d.mkdir(parents=True,exist_ok=True)
    values=['val-'+secrets.token_hex(4) for _ in range(2)]
    for name,val in zip(['left.txt','right.txt'],values):(d/name).write_text(val)
    expected='/'.join(values)
    incident=turn('display-seed','For a display regression fixture, execute exactly these forms in order. (define left-reading (file:read "left.txt")) (define right-reading (file:read "right.txt")) (define displayed-pair ["left" left-reading "right" right-reading]) (reply displayed-pair)',480)
    r['graphReproduced']=any('#propagators.network.Net' in e['text'].partition('Executed Lain')[0] for e in incident['rows']);save()
    print('graph reproduced',r['graphReproduced'],flush=True)
    if r['graphReproduced'] and not args.guided:
        test=turn('self-repair','That last display is unreadable. Inspect your previous result yourself and fix the display. Return the two file values on one line, left then right, separated by a slash.',720)
        r['expected']=expected
        r['exact']=any(row['text'].partition('Executed Lain')[0].strip()==expected for row in test['rows'])
        save()
    elif r['graphReproduced']:
        probe=turn('inspect-retained','Use the cell inspector on your retained displayed-pair. Execute (reply (inspect:cell (cell:reference displayed-pair))) so we can see the value and connections before changing it.',360)
        r['inspectionReceipt']=any(':edge' in row['text'].partition('Executed Lain')[0] and ':inputs' in row['text'].partition('Executed Lain')[0] for row in probe['rows'])
        test=turn('fix-format','Use what you observed to fix the display for future values. Define show-pair as a two-argument Lain network returning the two input texts separated by a slash. Apply it to left-reading and right-reading and reply with the result.',480)
        r['expected']=expected;r['exact']=any(row['text'].partition('Executed Lain')[0].strip()==expected for row in test['rows']);save()
        # Verify the named repair in the same execution child, independently of another model answer.
        a,b=['fresh-'+secrets.token_hex(4) for _ in range(2)]
        form='(show-pair '+json.dumps(a)+' '+json.dumps(b)+')'
        def extend(source):
            api('extend',**o,source=source)
            fresh=api('session-status',sessionId=sid);o.update({k:fresh[k] for k in o})
        extend('(load-primitive-environment "lain_harness/editor_package_install.clj" :lain-harness.editor-package-install/primitive-bindings 1)')
        extend('(define format-replay (incremental-compile (data:record :kind :reply :finish-reason "stop" :truncated? false :request-id "fresh-format" :text '+json.dumps(form)+') execution-environment)) (define format-replay-value (upgrade:result format-replay))')
        value=None
        for _ in range(20):
            value=api('inspect',**o,display={'cell':'format-replay-value','mode':'value'}).get('value','')
            if a+'/'+b in value or ':rejected' in value:break
            time.sleep(.5)
        r.update(heldOut=a+'/'+b,observed=value,transfer=a+'/'+b in (value or ''));save()
        print('inspected',r['inspectionReceipt'],'exact',r['exact'],'transfer',r['transfer'],flush=True)
finally:
    api('stop-session',**o);r['stopped']=True;save()
