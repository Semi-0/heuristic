"""Generate a private, deterministic reference from the pinned unmodified Go formatters."""
from pathlib import Path
import hashlib, json, os, shutil, subprocess
from contextlib import contextmanager

HERE = Path(__file__).resolve().parent
SCC = 'sha256:81ee004a00e169ec88f6efdb82da805dc00cab7be5180d2b351388a0c7f12d1a'
BASE = 'bc2796e01998ebc2d40818323f93113aed2542ea'
SOLVER = 'sha256:f4518e71c19fc9a51354ee5955d873667b91e23db35e9b8312e10a99dd920918'
KIT = Path(os.environ['K']) / 'kit'
ROOT = Path(os.environ['RUN'])
TASK = ROOT / 'task'
REF = ROOT / 'reference'
FIELDS = 'Language Location Filename Lines Code Comment Blank Complexity Bytes Uloc'.split()

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def docker(*args, timeout=30, **kw):
    return subprocess.run(['docker', *map(str, args)], check=True, stdout=subprocess.PIPE,
                          timeout=timeout, **kw).stdout

def limits():
    return ['--network=none', '--hostname=localhost', '--pull=never', '--cap-drop=ALL',
            '--security-opt=no-new-privileges', '--ulimit=core=0', '--memory=2g',
            '--memory-swap=2g', '--pids-limit=192', '--cpus=2', '--log-driver=none']

@contextmanager
def container(image, opts, ttl):
    cid = docker('create', *limits(), *opts, '--entrypoint=/usr/bin/sleep', image, ttl).decode().strip()
    try:
        docker('start', cid)
        yield cid
    finally:
        docker('rm', '-f', cid)

def rows():
    names = ['z.go', 'a.go', 'same.go', 'same.go', 'a,b.go', '雪.go', 'q"u.go', 'x.go',
             'new.go', 'b.go', 'last.go']
    groups = [[0, 1, 7], [], [4], [6, 1], [6, 4, 1], [3, 5, 0, 2, 6, 1, 4],
              [1, 4, 2, 0, 6, 5, 3], [7, 9, 6, 8, 0, 2, 4, 5, 3, 10, 1]]
    def make(i):
        # Distinct paths even when name and counts coincide.
        n = 2 if i == 3 else i
        return dict(zip(FIELDS, ('Go', f'd{i}/{names[i]}', names[i], n+3, n+1, 1, 1, n%4, 31+n, n+1)))
    return [[make(i) for i in order] for order in groups]

def build():
    REF.mkdir()
    shutil.copytree(HERE/'public', TASK)
    subprocess.run([str(Path.home()/'.local/opt/java21/bin/javac'), '--release', '21',
                    '-d', TASK/'classes', TASK/'Feed.java'], check=True)
    data = rows()
    (REF/'sets.json').write_text(json.dumps(data))
    with container(SCC, [], 420) as cid:
        def execute(cmd):
            return docker('exec',cid,'/bin/bash','-ec',cmd,timeout=390)
        if execute('git rev-parse HEAD').decode().strip() != BASE:
            raise ValueError('Wrong SCC base')
        execute('git diff --exit-code HEAD; mkdir /tmp/ref')
        docker('cp',HERE/'reference_test.go',cid+':/app/processor/jvm_reference_test.go')
        docker('cp',REF/'sets.json',cid+':/tmp/sets.json')
        execute('GOPROXY=off GOMAXPROCS=2 go test ./processor -run "^TestJVMReference$" -count=1 -timeout 120s')
        docker('cp',cid+':/tmp/ref/.',REF)
    for i, records in enumerate(data):
        lines = ['\t'.join(map(str, [k, *row.values()]))+'\n' for k,row in enumerate(records)]
        (REF/f'{i}.tsv').write_text(''.join(lines))
        for mode in ('csv','stream'):
            if len((REF/f'{i}.{mode}').read_bytes().splitlines()) != len(records)+1:
                raise ValueError('Reference incomplete')
    for ext in ('tsv','csv','stream'):
        shutil.copyfile(REF/('0.'+ext),TASK/('sample.'+ext))
    print('Ordinary SCC references ready', len(data), 'fixtures')

if __name__ == '__main__':
    build()
