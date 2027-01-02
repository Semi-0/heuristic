"""Pin tools, task and fixtures in the private study directory before admission."""
from pathlib import Path
import sys
from fixtures import HERE, ROOT, KIT, SOLVER, SCC, BASE, digest
from trial import write, read

def files(root):
    return sorted(p for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts)

def freeze():
    if any((ROOT/(arm+'-start.json')).exists() for arm in 'EF'):
        raise RuntimeError('Never refreeze a timed attempt')
    controls=read(ROOT/'controls.json')
    assert controls['retain']['failures']==['bound','stats']
    assert controls['lose']['failures']==controls['duplicate']['failures']==['bytes']
    assert all(controls[t]=='passed' for t in ('clj','lain','rejected'))
    assert controls['valid']['failures']==[]
    pinned={}
    for root in (HERE,ROOT/'task',ROOT/'reference',ROOT/'source',ROOT/'seed',ROOT/'arms',KIT,
                 Path.home()/'projects/autolith-runtime/releases/v0.84.0-aarch64-linux'):
        for p in files(root):
            pinned[str(p)]=digest(p)
    for p in [ROOT/'controls.json',ROOT/'scripted.json',ROOT.parent/'D-released.json',
              Path.home()/'projects/wired-autolith-lain-20261219/adapters/relay.py']:
        pinned[str(p)]=digest(p)
    write(ROOT/'frozen.json',dict(files=pinned,image=SOLVER,reference=SCC,revision=BASE))
    print(digest(ROOT/'frozen.json'))

if __name__=='__main__':freeze()
