"""Offline verifier. Candidate code runs only in a clean, restricted container."""
import collections
import hashlib
import json
from pathlib import Path
import re
import time
from fixtures import REF, digest
from jvm_sandbox import sandbox, checked, invoke

LIMIT = '--bounded-memory-max-in-memory-files'
DIR = '--bounded-memory-dir'
STATS = '--bounded-memory-stats'
OUT = '/tmp/result'
SPILL = '/tmp/fresh-spill'
# Separate modes, destination, input order and tie cases.
VALID = [
    (1, 1, 'both', False, True),
    (2, 1, 'csv', False, False),
    (3, 2, 'stream', True, True),
    (4, 2, 'both', False, False),
    (5, 1, 'csv', True, True),
    (5, 3, 'stream', False, True),
    (6, 4, 'both', True, False),
    (7, 2, 'both', False, True),
    (7, 1, 'stream', False, False),
]
INVALID = ['omit-max','omit-dir','zero','negative','nonnumeric','empty-dir',
           'omit-format','omit-out','unknown','format']

def argv(k, mode, dest, stats, bad=None):
    spec = {LIMIT:str(k), DIR:SPILL, '--format':mode, '--out':OUT if dest else '-'}
    if bad and bad.startswith('omit-'):
        del spec[{'omit-max':LIMIT, 'omit-dir':DIR, 'omit-format':'--format',
                  'omit-out':'--out'}[bad]]
    elif bad in ('zero','negative','nonnumeric'):
        spec[LIMIT]={'zero':'0','negative':'-1','nonnumeric':'no'}[bad]
    elif bad=='empty-dir':
        spec[DIR]=''
    elif bad=='format':
        spec['--format']='invalid'
    keys=list(spec)
    if dest: keys.reverse()
    args=[v for key in keys for v in (key,spec[key])]
    if stats: args.insert(0,STATS)
    if bad=='unknown': args.append('--extra')
    return args

def observe(stderr, lines):
    active, ids, replayed, messages = {}, [], [], []
    peak=eof=0
    legal=True
    for line in stderr.splitlines(keepends=True):
        if not line.startswith(b'@lease '):
            messages.append(line)
            continue
        if line==b'@lease EOF\n':
            eof+=1
            continue
        opened=re.fullmatch(rb'@lease ([IR]) (\d+) (\d+)\n',line)
        closed=re.fullmatch(rb'@lease C (\d+)\n',line)
        if opened:
            tag,handle,key=opened.groups()
            legal &= handle not in active and int(key)<len(lines)
            active[handle]=key
            if tag==b'I':
                legal &= not eof
                ids.append(int(key))
            else:
                replayed.append(int(key))
            peak=max(peak,len(active))
        elif closed:
            legal &= active.pop(closed[1],None) is not None
        else:
            legal=False
    return (legal and not active and eof>0 and ids==list(range(len(lines))),
            peak, set(replayed), b''.join(messages))

# The candidate has exited. Only regular, bounded files are inspected.
INSPECT = r"""
import base64,json,os,stat
def file(p):
 s=os.lstat(p)
 if not stat.S_ISREG(s.st_mode) or s.st_size>65536: raise ValueError()
 return base64.b64encode(open(p,'rb').read()).decode()
d='/tmp/fresh-spill'
isdir=os.path.isdir(d) and not os.path.islink(d)
paths=os.listdir(d) if isdir else []
if len(paths)>64: raise ValueError()
print(json.dumps([isdir,[file(os.path.join(d,p)) for p in paths],
 file('/tmp/result') if os.path.lexists('/tmp/result') else None]))
"""
def case(files, target, setting, bad=None):
    import base64
    i,k,mode,dest,stats=setting
    source=REF/f'{i}.tsv'
    lines=source.read_bytes().splitlines()
    expected=b''.join((REF/f'{i}.{name}').read_bytes() for name in
                      (('csv','stream') if mode=='both' else (mode,)))
    args=argv(k,mode,dest,stats,bad)
    info=dict(fixture=i,input=digest(source),args=args,expected=hashlib.sha256(expected).hexdigest())
    start=time.monotonic()
    with sandbox(target,files=files,ttl=65) as cid:
        checked(cid,'cat >/tmp/input.tsv',data=source.read_bytes())
        if dest: checked(cid,'printf "%4096s" old >/tmp/result')
        code,out,err=invoke(cid,['/opt/task/report',*args],timeout=35,env={'SCC_INPUT':'/tmp/input.tsv'})
        info.update(seconds=round(time.monotonic()-start,3),exit=code)
        if bad:
            info['checks']=dict(rejected=0<code<126,quiet=not out,
                                diagnostic=bool(err.strip()), no_read=b'@lease ' not in err,
                                launched=not any(s in err for s in (
                                    b'FileNotFoundException', b'Could not locate',
                                    b'ClassNotFoundException', b'Syntax error',
                                    b'Could not find or load main class')))
            return info
        rc,listing,_=invoke(cid,['python3','-I','-c',INSPECT])
    isdir,spills,output=json.loads(listing) if rc==0 else (False,[],None)
    actual=base64.b64decode(output) if dest and output is not None else out
    observed,peak,replayed,diag=observe(err,lines)
    payloads=[base64.b64decode(b) for b in spills]
    spilled={row for b in payloads for row in b.splitlines()}
    valid_spills=(all(b.endswith(b'\n') for b in payloads) and spilled<=set(lines)
                  and len(spilled)>=max(0,len(lines)-k))
    spilled_ids={j for j,line in enumerate(lines) if line in spilled}
    want=f'records={len(lines)} peak={peak} spilled={len(spilled)}\n'.encode() if stats else b''
    info.update(peak=peak,spilled=len(spilled),replayed=len(replayed),
                output=hashlib.sha256(actual).hexdigest(),diagnostic_bytes=len(diag))
    info['checks']=dict(exit_ok=code==0, destination=(not out and output is not None) if dest else output is None,
                        bytes=actual==expected, lifecycle=observed, bound=peak<=k,
                        stats=diag==want, spill=isdir and valid_spills,
                        replay=replayed<=spilled_ids and len(replayed)>=max(0,len(lines)-k))
    return info

def grade(files,target,folder):
    folder.mkdir()
    outcomes=[]
    for n,(setting,bad) in enumerate([(s,None) for s in VALID]+[(VALID[3],b) for b in INVALID]):
        try:
            row=case(files,target,setting,bad)
        except Exception as exc:
            row=dict(fixture=setting[0],issue=type(exc).__name__,checks={'completed':False})
        row.update(number=n,invalid=bad,passed=all(row['checks'].values()))
        outcomes.append(row)
        (folder/f'{n:02}.json').write_text(json.dumps(row,indent=2))
    results=dict(cases=len(outcomes),passed=sum(r['passed'] for r in outcomes),
                 valid=sum(r['passed'] for r in outcomes if not r['invalid']),
                 invalid=sum(r['passed'] for r in outcomes if r['invalid']),
                 failures=dict(collections.Counter(k for r in outcomes for k,v in r['checks'].items() if not v)))
    (folder/'summary.json').write_text(json.dumps(results,indent=2))
    return results
