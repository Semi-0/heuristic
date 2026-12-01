"""One real editor conversation. Relay completed tool outputs only if needed."""
import json
import re
import argparse
import time
from pathlib import Path
from editor_api import api

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--template", required=True)
parser.add_argument("--files", type=Path, required=True)
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--journal-receipts", action="store_true")
args = parser.parse_args()
out = args.out
out.mkdir(parents=True, exist_ok=False)
manifest = ('This session maintains the west tank monitor. Its workspace module alert.lain is a '
            'two-input Lain network taking a live reading and a floor. A downstream connection '
            'publishes its numeric deficit to context below the floor and stays quiet on normal '
            'or repeated readings. The monitor loads saved changes to alert.lain. incident.txt '
            'holds the instrument log. Use (file:read "path") and (file:write "path" "source") '
            'for workspace files. Leave a brief maintenance report when finished.')
symptom = 'The west tank fell below its floor and the expected update never arrived. Can you look into it?'
source_session = api('session-status', sessionId=args.template)
source = source_session['source']
start = source.index('(define context')
end = source.index('\n\n', start)
original_context = source[start:end].replace('(define context', '(define ordinary-context', 1)
entry = (source[:start] + original_context + '\n(define context (text:format "%s\\n%s" ordinary-context '
         + json.dumps(manifest) + '))' + source[end:] + '\n(interact (textbox chat-io))')
sid = api('open-session', source=entry)['sessionId']
def status(): return api('session-status', sessionId=sid)
def owner(): return {k:status_row[k] for k in ('sessionId','runId','generation')}
status_row = status()
ident = owner()
report = {**ident, 'manifest':manifest, 'symptom':symptom, 'relayed':[], 'rows':[]}
def save():
    q=out/'editor.json.tmp';q.write_text(json.dumps(report,indent=2)+'\n');q.replace(out/'editor.json')
def submit(msg_id, text):
    api('user-message', **ident, inputId='soul-fixture', messageId=msg_id, text=text)
def widget():
    return api('inspect', **ident, textboxUpdates=True, display={'cell':'@display','mode':'value'})['widget']
folder = args.files/ident['runId']
candidate = folder/'alert.lain'
initial = (Path(__file__).parent/'fixtures/original.lain').read_text()
try:
    folder.mkdir(parents=True,exist_ok=True)
    with candidate.open('x') as f: f.write(initial)
    incident='west tank | floor 10\n' + '\n'.join(f'reading {x} | context publications []' for x in [13,6,12,9,14])+'\n'
    (folder/'incident.txt').write_text(incident)
    print('fresh session',sid,ident['runId'],flush=True)
    save();submit('west-missed',symptom)
    last=None;updated=time.monotonic();serviced=0;debrief=False
    deadline=time.monotonic()+720
    while time.monotonic()<deadline:
        w=widget(); all_rows=w.get('entries',[])
        rows=[{k:x.get(k) for k in ('label','text')} for x in all_rows if 'thinking' not in x['label'].lower()]
        signature=[(x['label'],x['text']) for x in rows]
        if signature!=last:
            last=signature;updated=time.monotonic()
            report['rows']=rows;save()
            print('visible labels',[x['label'] for x in rows],flush=True)
        if candidate.read_text()!=initial and 'firstSaved' not in report:
            snapshot=candidate.read_text();(out/'candidate.lain').write_text(snapshot)
            report['firstSaved']=snapshot;save()
        active=w.get('pending') or (all_rows and 'thinking' in all_rows[-1]['label'].lower())
        if active or time.monotonic()-updated<4 or len(rows)<=serviced:
            time.sleep(2);continue
        row=rows[-1]
        if row['label'] not in ('Lain','Reference page','Execution result'):
            time.sleep(2);continue
        display,_,code=row['text'].partition('Executed Lain')
        if debrief:
            report['terminal']='maintenance report';break
        if 'firstSaved' in report:
            if '(reply ' in code and len(display.strip())>60:
                report['terminal']='maintenance report';break
            debrief=True;serviced=len(rows)
            submit('west-report','Please record what caused the incident and what you changed.');continue
        if len(report['relayed'])>=8:
            report['terminal']='receipt limit';break
        tool=any(k in code for k in ('file:read','[:read','file:write','[:write','cli:run','[:cli','docs:read','file:compile'))
        if not tool and row['label']=='Lain':
            report['terminal']='finished without saved change';break
        numbers=list(dict.fromkeys(re.findall(r'read output [“"][^”\n]*?[”"] \(#(\d+) ·',row['text'])))
        # Published row numbers start at one. Use the actual chronological event text.
        if args.journal_receipts and numbers:
            symbols=[f"trial-read-{len(report['relayed'])}-{num}" for num in numbers]
            forms='\n'.join(f'(define {sym} (result:get chronology {int(num)-1} :text))' for sym,num in zip(symbols,numbers))
            api('extend',**ident,source=forms)
            status_row=status();ident=owner()
            outputs=[api('inspect',**ident,display={'cell':sym,'mode':'value'})['value'] for sym in symbols]
            report.setdefault('sourceReceipts',[]).append({'sequences':numbers,'values':outputs})
            feedback='Editor file-read receipts:\n'+'\n'.join(outputs)
        else:
            feedback='Editor observation for your current task:\n'+display.strip()[:4000]
        report['relayed'].append(feedback);serviced=len(rows);save()
        submit(f'west-receipt-{len(report["relayed"])}',feedback)
    else: report['terminal']='time limit'
finally:
    if candidate.exists() and candidate.read_text()!=initial and not (out/'candidate.lain').exists():
        (out/'candidate.lain').write_text(candidate.read_text())
    report['sameRun']=status()['runId']==ident['runId']
    api('stop-session',**ident)
    report['stopped']=True;save();print(report.get('terminal'),flush=True)
